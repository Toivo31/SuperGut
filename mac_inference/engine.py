"""Thread-safe decision engine with atomic paired head/LoRA switching."""
from collections import OrderedDict,defaultdict
import threading,time
from pathlib import Path
import mlx.core as mx
from mlx.utils import tree_flatten
from .bundles import read_bundle
from .head import HeadConfig,ValueHead


def joined(*parts):return '\n\n'.join(part for part in parts if part)


def decision_texts(context,question,choices,layout):
    if layout=='CQ|A':return joined(context,question),list(choices)
    if not context or not question:raise ValueError('This contextual bundle needs both context and question')
    if layout=='C|QA':return context,[joined(question,choice) for choice in choices]
    if layout=='C|CQA':return context,[joined(context,question,choice) for choice in choices]
    raise ValueError('Unknown layout')


class Engine:
    def __init__(self,encoder,bundle_directory,*,cache_size=2048,head_token_budget=4096,max_questions=128,max_choices=1024):
        if cache_size<0 or head_token_budget<1:raise ValueError('Invalid cache/head limits')
        self.encoder=encoder;self.cache_size=cache_size;self.head_token_budget=head_token_budget
        self.max_questions=max_questions;self.max_choices=max_choices;self.lock=threading.RLock()
        self.embeddings=OrderedDict();self.projections=OrderedDict();self.manifest=None;self.head=None
        self.switch(bundle_directory)

    @classmethod
    def load(cls,encoder_directory,bundle_directory,**kwargs):
        from .encoder import Encoder
        encoder_keys={'batch_size','token_budget','prefix_mode','prefix_min_tokens','prefix_cache_bytes','suffix_batch_size'}
        settings={key:kwargs.pop(key) for key in list(kwargs) if key in encoder_keys}
        return cls(Encoder.load(encoder_directory,**settings),bundle_directory,**kwargs)

    def clear_cache(self):
        with self.lock:self.embeddings.clear();self.projections.clear();self.encoder.clear_caches()

    def switch(self,directory):
        with self.lock:
            manifest=read_bundle(directory)
            if self.manifest and manifest['bundle_id']==self.manifest['bundle_id']:return self.info()
            # No live state changes until all hashes, tensors, shapes, and modules validate.
            head=ValueHead(HeadConfig(**manifest['head']['config']))
            head.load_weights(str(Path(directory)/manifest['head']['file']),strict=True);head.eval();mx.eval(head.parameters())
            arrays=[value for _,value in tree_flatten(head.parameters())]
            if not all(mx.issubdtype(value.dtype,mx.floating) for value in arrays) or not bool(mx.all(mx.stack([mx.all(mx.isfinite(value)) for value in arrays])).item()):raise ValueError('Head contains non-floating or non-finite weights')
            prepared=self.encoder.prepare_adapter(manifest.get('adapter'),directory)
            self.encoder.install_adapter(prepared)
            self.head=head;self.manifest=manifest;self.bundle_directory=str(Path(directory).resolve())
            self.encoder.max_tokens=manifest['max_tokens'];self.clear_cache()
            return self.info()

    def info(self):
        with self.lock:
            return dict(backend='mlx',metal_available=mx.metal.is_available(),device=str(mx.default_device()),bundle_id=self.manifest['bundle_id'],bundle_directory=self.bundle_directory,base=self.manifest['base'],layout=self.manifest['layout'],lora=self.manifest['adapter'] is not None,max_tokens=self.manifest['max_tokens'],suffix_batch_size=getattr(self.encoder,'suffix_batch_size',1),embedding_cache_entries=len(self.embeddings),projection_cache_entries=len(self.projections),prefix_cache_bytes=self.encoder.prefix_bytes)

    def _remember(self,cache,key,value):
        if not self.cache_size:return
        cache[key]=value;cache.move_to_end(key)
        while len(cache)>self.cache_size:cache.popitem(last=False)

    def _project_many(self,requests,features):
        """One GEMM per bounded chunk, rather than one synchronized GEMV per text."""
        projected={};hits=misses=batches=0
        for kind,texts in [('context',[q for q,_ in requests]),
                           ('choice',[text for _,answers in requests for text in answers])]:
            missing=[]
            for text in dict.fromkeys(texts):
                key=(kind,text)
                if key in self.projections:
                    self.projections.move_to_end(key);projected[key]=self.projections[key];hits+=1
                else:missing.append(text);misses+=1
            projection=self.head.context_projection if kind=='context' else self.head.choice_projection
            for start in range(0,len(missing),256):
                chunk=missing[start:start+256]
                values=projection(mx.stack([features[text] for text in chunk]).astype(projection.weight.dtype))
                mx.eval(values);batches+=1
                for text,value in zip(chunk,values):
                    key=(kind,text);projected[key]=value;self._remember(self.projections,key,value)
        return projected,dict(projection_hits=hits,projection_misses=misses,projection_batches=batches)

    def predict(self,context,questions):
        with self.lock:
            start=time.perf_counter()
            if not isinstance(context,str):raise ValueError('context must be a string')
            if not isinstance(questions,list) or not 1<=len(questions)<=self.max_questions:raise ValueError('Invalid number of questions')
            requests=[];all_texts=[];prefix_groups=[]
            for request in questions:
                if not isinstance(request,dict):raise ValueError('Each question must be an object')
                question=request.get('question','');choices=request.get('choices')
                if not isinstance(question,str) or not isinstance(choices,list) or not 2<=len(choices)<=self.max_choices:raise ValueError('Each question needs 2..max_choices choices')
                if not all(isinstance(choice,str) and choice.strip() for choice in choices):raise ValueError('Choices must be nonempty strings')
                q,answers=decision_texts(context,question,choices,self.manifest['layout'])
                if not q.strip():raise ValueError('Context plus question is empty')
                requests.append((q,answers));all_texts.extend([q,*answers])
                if self.manifest['layout']=='C|CQA':prefix_groups.append([q,*answers])
                elif self.manifest['layout']=='C|QA' and question.strip():prefix_groups.append([question,*answers])
            if self.manifest['layout']=='CQ|A' and context.strip():
                prefix_groups.append([context,*dict.fromkeys(q for q,_ in requests)])
            unique=list(dict.fromkeys(all_texts));values={text:self.embeddings[text] for text in unique if text in self.embeddings}
            for text in values:self.embeddings.move_to_end(text)
            missing=[text for text in unique if text not in values];hits=len(values)
            if missing:
                fresh=self.encoder.encode_many(missing,prefix_groups)
                for text,value in fresh.items():values[text]=value;self._remember(self.embeddings,text,value)
                encoder_stats=dict(self.encoder.stats)
            else:encoder_stats=dict(prefill_tokens=0,encoder_batches=0,prefix_hits=0,prefix_branches=0)
            encoded=time.perf_counter();groups=defaultdict(list)
            for index,(q,answers) in enumerate(requests):groups[len(answers)].append(index)
            projected,projection_stats=self._project_many(requests,values)
            probabilities=[None]*len(requests);logits=[None]*len(requests)
            for count,indices in groups.items():
                batch_limit=max(1,min(32,self.head_token_budget//count))
                for start_index in range(0,len(indices),batch_limit):
                    batch=indices[start_index:start_index+batch_limit]
                    q=mx.stack([projected['context',requests[i][0]] for i in batch])
                    a=mx.stack([mx.stack([projected['choice',text] for text in requests[i][1]]) for i in batch])
                    scores=self.head.score_projected(q,a)
                    finite=mx.all(mx.isfinite(scores))
                    probs=mx.softmax(scores.astype(mx.float32),axis=-1);mx.eval(scores,probs,finite)
                    if not bool(finite.item()):raise RuntimeError('Non-finite head output')
                    for index,s,p in zip(batch,scores.tolist(),probs.tolist()):logits[index]=s;probabilities[index]=p
            done=time.perf_counter()
            return dict(backend='mlx',metal_available=mx.metal.is_available(),device=str(mx.default_device()),bundle_id=self.manifest['bundle_id'],layout=self.manifest['layout'],probabilities=probabilities,logits=logits,choices=[max(range(len(row)),key=row.__getitem__) for row in probabilities],timing_ms=dict(encoding=(encoded-start)*1000,head=(done-encoded)*1000,total=(done-start)*1000),cache=dict(embedding_hits=hits,embedding_misses=len(missing),**projection_stats,**encoder_stats))

    def rank(self,state,choices,question=''):
        return self.predict(state,[dict(question=question,choices=choices)])
