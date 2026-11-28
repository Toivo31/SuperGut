"""Quantized Qwen3 hidden-state pooling, batching, and isolated prefix branches."""
from collections import OrderedDict
import json,math
from pathlib import Path
import mlx.core as mx
import mlx.nn as nn
from mlx_lm.models.cache import make_prompt_cache,KVCache
from .bundles import BASE,BASE_REVISION,digest,safe_file,PROJECTIONS


class LoRAProjection(nn.Module):
    def __init__(self,linear,a,b,scale):
        super().__init__();self.linear=linear;self.lora_a=a;self.lora_b=b;self.scale=scale
    def __call__(self,x):
        base=self.linear(x)
        update=((x.astype(self.lora_a.dtype)@self.lora_a)@self.lora_b)*self.scale
        return base+update.astype(base.dtype)


def parent_at(model,path):
    pieces=path.split('.');parent=model
    for piece in pieces[:-1]:parent=parent[int(piece)] if piece.isdigit() else getattr(parent,piece)
    return parent,pieces[-1]


def pool(hidden,lengths):
    last=hidden[mx.arange(len(lengths)),mx.array(lengths,dtype=mx.int32)-1].astype(mx.float32)
    return last/mx.maximum(mx.linalg.norm(last,axis=-1,keepdims=True),1e-12)


class Encoder:
    def __init__(self,model,tokenizer,*,batch_size=8,token_budget=2048,max_tokens=2048,prefix_mode='auto',prefix_min_tokens=256,prefix_cache_bytes=256*1024**2,suffix_batch_size=1):
        if batch_size<1 or token_budget<1 or max_tokens<1 or prefix_cache_bytes<0 or suffix_batch_size<1:raise ValueError('Invalid encoder limits')
        if prefix_mode not in {'off','on','auto'}:raise ValueError('prefix_mode must be off, on, or auto')
        self.model=model;self.tokenizer=tokenizer;self.batch_size=batch_size;self.token_budget=token_budget;self.max_tokens=max_tokens
        self.prefix_mode=prefix_mode;self.prefix_min_tokens=prefix_min_tokens;self.prefix_cache_bytes=prefix_cache_bytes
        self.suffix_batch_size=suffix_batch_size
        self.prefixes=OrderedDict();self.prefix_bytes=0;self.token_cache=OrderedDict();self.token_cache_tokens=0;self.base_modules={}
        for index,layer in enumerate(model.model.layers):
            for suffix in PROJECTIONS:
                path=f'model.layers.{index}.{suffix}';parent,key=parent_at(model,path);self.base_modules[path]=getattr(parent,key)
        self.active_paths=set();self.stats={}

    @classmethod
    def load(cls,directory,**kwargs):
        from mlx_lm import load
        root=Path(directory);meta=json.loads((root/'encoder.json').read_text())
        if meta.get('base')!=BASE or meta.get('base_revision')!=BASE_REVISION:raise ValueError('Encoder provenance differs; run prepare-encoder with the pinned base')
        for name,checksum in meta['files'].items():
            if digest(safe_file(root,name))!=checksum:raise ValueError('Encoder file checksum differs: '+name)
        model,tokenizer,config=load(str(root),lazy=True,return_config=True,tokenizer_config={'trust_remote_code':False},trust_remote_code=False)
        if model.model_type!='qwen3' or model.args.hidden_size!=4096 or len(model.layers)!=36:raise ValueError('Expected the trained Qwen3-8B architecture')
        quant=config.get('quantization',config.get('quantization_config',{}))
        if quant.get('bits')!=4 or quant.get('group_size')!=64:raise ValueError('Expected 4-bit/group-64 MLX encoder')
        # Serving only needs hidden states, not vocabulary-sized output logits.
        if hasattr(model,'lm_head'):delattr(model,'lm_head')
        model.eval();mx.eval(model.parameters());mx.clear_cache()
        return cls(model,tokenizer,**kwargs)

    def clear_caches(self):
        self.prefixes.clear();self.prefix_bytes=0;self.token_cache.clear();self.token_cache_tokens=0

    def tokens(self,text):
        if text in self.token_cache:
            self.token_cache.move_to_end(text);return self.token_cache[text]
        ids=self.tokenizer.encode(text,add_special_tokens=False)
        if not ids or len(ids)>self.max_tokens:raise ValueError(f'Input has {len(ids)} tokens; allowed 1..{self.max_tokens}. Inputs are never truncated.')
        self.token_cache[text]=ids;self.token_cache_tokens+=len(ids)
        while len(self.token_cache)>8192 or self.token_cache_tokens>262144:
            _,old=self.token_cache.popitem(last=False);self.token_cache_tokens-=len(old)
        return ids

    def prepare_adapter(self,spec,root):
        """Validate/evaluate every replacement before changing any live module."""
        prepared={}
        if spec:
            weights=mx.load(str(safe_file(root,spec['file'])));expected=set()
            for path,config in spec['modules'].items():
                if path not in self.base_modules:raise ValueError('Adapter target absent from encoder: '+path)
                akey=path+'.lora_a';bkey=path+'.lora_b';expected.update([akey,bkey])
                if akey not in weights or bkey not in weights:raise ValueError('Incomplete adapter pair')
                a,b=weights[akey],weights[bkey];linear=self.base_modules[path];out_dim,in_dim=linear.weight.shape
                if isinstance(linear,nn.QuantizedLinear):in_dim=in_dim*32//linear.bits
                rank=config['rank'];scale=config['scale']
                if type(rank) is not int or rank<1 or not math.isfinite(scale) or scale<=0:raise ValueError('Invalid adapter rank/scale')
                if tuple(a.shape)!=(in_dim,rank) or tuple(b.shape)!=(rank,out_dim):raise ValueError('Adapter shape differs: '+path)
                prepared[path]=LoRAProjection(linear,a,b,scale)
            if set(weights)!=expected:raise ValueError('Unused or missing adapter tensors')
            mx.eval(*weights.values())
            if not all(mx.issubdtype(value.dtype,mx.floating) for value in weights.values()) or not bool(mx.all(mx.stack([mx.all(mx.isfinite(value)) for value in weights.values()])).item()):raise ValueError('Adapter contains non-floating or non-finite weights')
        # Include old-only targets so switching to a subset, or no LoRA, restores the base.
        return {path:prepared.get(path,self.base_modules[path]) for path in self.active_paths|prepared.keys()},set(prepared)

    def install_adapter(self,prepared):
        replacements,new_paths=prepared;previous=[]
        try:
            for path,module in replacements.items():
                parent,key=parent_at(self.model,path);previous.append((parent,key,getattr(parent,key)));setattr(parent,key,module)
        except BaseException:
            for parent,key,module in reversed(previous):setattr(parent,key,module)
            raise
        self.active_paths=new_paths;self.model.eval()

    def _batch(self,texts,tokens,result,prefix_cache=None):
        remaining=sorted(texts,key=lambda text:len(tokens[text]));cursor=0
        prefix_length=prefix_cache[0].offset if prefix_cache else 0
        batch_limit=min(self.batch_size,self.suffix_batch_size) if prefix_cache is not None else self.batch_size
        pad=self.tokenizer.pad_token_id
        if pad is None:pad=self.tokenizer.eos_token_id
        if pad is None:raise ValueError('Tokenizer has no valid padding token')
        while cursor<len(remaining):
            end=cursor+1
            while end<len(remaining) and end-cursor<batch_limit and (end-cursor+1)*(prefix_length+len(tokens[remaining[end]]))<=self.token_budget:end+=1
            batch=remaining[cursor:end];lengths=[len(tokens[text]) for text in batch];width=max(lengths)
            # Right padding cannot affect earlier real tokens in this causal decoder.
            # Real positions start at zero; gather each row's last REAL token, never the pad.
            inputs=mx.array([tokens[text]+[pad]*(width-len(tokens[text])) for text in batch],dtype=mx.int32)
            cache=None
            if prefix_cache is not None:
                cache=[]
                for layer in prefix_cache:
                    if type(layer) is not KVCache:raise ValueError('Expected Qwen3 KVCache')
                    # Fresh cache objects share immutable prefix array views. MLX's
                    # updates replace arrays; the retained prefix is never mutated.
                    fork=KVCache();keys,values=layer.keys_and_values()
                    fork.keys=mx.broadcast_to(keys,(len(batch),*keys.shape[1:]))
                    fork.values=mx.broadcast_to(values,(len(batch),*values.shape[1:]))
                    fork.offset=layer.offset;cache.append(fork)
            values=pool(self.model.model(inputs,cache=cache),lengths);mx.eval(values)
            for text,value in zip(batch,values):result[text]=value
            self.stats['prefill_tokens']+=len(batch)*width;self.stats['encoder_batches']+=1;cursor=end
            if prefix_cache is not None:self.stats['prefix_branches']+=len(batch)

    def _prefix(self,ids):
        key=tuple(ids)
        if key in self.prefixes:
            self.prefixes.move_to_end(key);self.stats['prefix_hits']+=1;return self.prefixes[key][0]
        cache=make_prompt_cache(self.model);hidden=self.model.model(mx.array([ids],dtype=mx.int32),cache=cache)
        arrays=[v for layer in cache for v in layer.state if isinstance(v,mx.array)]
        last=pool(hidden,[len(ids)])[0];mx.eval(last,*arrays)
        value=(cache,last);size=sum(array.nbytes for array in arrays)+last.nbytes
        if size<=self.prefix_cache_bytes:
            while self.prefixes and self.prefix_bytes+size>self.prefix_cache_bytes:
                _,(_,old_size)=self.prefixes.popitem(last=False);self.prefix_bytes-=old_size
            self.prefixes[key]=(value,size);self.prefix_bytes+=size
        self.stats['prefill_tokens']+=len(ids);self.stats['encoder_batches']+=1
        return value

    def encode_many(self,texts,prefix_groups=()):
        texts=list(dict.fromkeys(texts));tokens={text:self.tokens(text) for text in texts};result={}
        request_prefix_key=None;request_prefix_value=None
        self.stats=dict(prefill_tokens=0,encoder_batches=0,prefix_hits=0,prefix_branches=0)
        if self.prefix_mode!='off':
            for group in prefix_groups:
                candidates=list(dict.fromkeys(text for text in group[1:] if text in tokens and text not in result))
                if not candidates:continue
                sequences=[self.tokens(group[0])]+[tokens[text] for text in candidates]
                prefix=list(sequences[0]);length=len(prefix)
                for seq in sequences[1:]:
                    limit=min(length,len(seq));i=0
                    while i<limit and prefix[i]==seq[i]:i+=1
                    length=i
                if not length:continue
                prefix=prefix[:length]
                cached=tuple(prefix) in self.prefixes or tuple(prefix)==request_prefix_key
                if self.prefix_mode=='auto' and not cached and (length<self.prefix_min_tokens or len(candidates)<3):continue
                if tuple(prefix)==request_prefix_key:
                    cache,last=request_prefix_value;self.stats['prefix_hits']+=1
                else:
                    cache,last=self._prefix(prefix);request_prefix_key=tuple(prefix);request_prefix_value=(cache,last)
                branch_texts=list(dict.fromkeys(([group[0]] if group[0] in tokens else [])+candidates))
                suffixes={}
                for text in branch_texts:
                    if text in result:continue
                    suffix=tokens[text][length:]
                    if not suffix:result[text]=last;continue
                    suffixes[text]=suffix
                self._batch(list(suffixes),suffixes,result,prefix_cache=cache)
        self._batch([text for text in texts if text not in result],tokens,result)
        return result
