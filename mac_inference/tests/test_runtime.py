import copy,hashlib,json,os
from pathlib import Path
from dataclasses import asdict
import numpy as np
import pytest
import mlx.core as mx
from mac_inference.head import HeadConfig,ValueHead,convert_pytorch_weights
from mac_inference.encoder import Encoder,LoRAProjection,parent_at
from mac_inference.bundles import convert_peft,export_bundle,read_bundle,digest,import_checkpoint,BASE,BASE_REVISION
from mac_inference.engine import Engine,decision_texts


def torch_head(config):
    import torch
    from mac_inference.reference_head import ValueHead as Reference,HeadConfig as ReferenceConfig
    torch.manual_seed(7)
    return Reference(ReferenceConfig(**asdict(config))).eval()


def convert_reference(reference,config):
    return convert_pytorch_weights({key:mx.array(value.detach().numpy()) for key,value in reference.state_dict().items()},config)


def test_head_math_parity_and_permutation():
    import torch
    c=HeadConfig(embedding_dim=32,width=16,layers=2,attention_heads=4)
    reference=torch_head(c);head=ValueHead(c);head.load_weights(list(convert_reference(reference,c).items()));head.eval()
    rng=np.random.default_rng(3);q=rng.normal(size=(3,32)).astype('float32');a=rng.normal(size=(3,7,32)).astype('float32')
    with torch.inference_mode():expected=reference(torch.from_numpy(q),torch.from_numpy(a)).numpy()
    actual=np.array(head(mx.array(q),mx.array(a)))
    np.testing.assert_allclose(actual,expected,atol=3e-6,rtol=3e-6)
    perm=[4,1,6,0,3,5,2];changed=np.array(head(mx.array(q),mx.array(a[:,perm])))
    np.testing.assert_allclose(changed,actual[:,perm],atol=3e-6,rtol=3e-6)
    # Grouped head batching must keep independent questions independent.
    separate=np.concatenate([np.array(head(mx.array(q[i:i+1]),mx.array(a[i:i+1]))) for i in range(3)])
    np.testing.assert_allclose(separate,actual,atol=3e-6,rtol=3e-6)


class Tokenizer:
    pad_token_id=0;eos_token_id=2
    def encode(self,text,add_special_tokens=False):return [1+ord(char)%31 for char in text]


def tiny_encoder(prefix_mode='off'):
    from mlx_lm.models.qwen3 import Model,ModelArgs
    args=ModelArgs(model_type='qwen3',hidden_size=16,num_hidden_layers=2,intermediate_size=32,num_attention_heads=2,rms_norm_eps=1e-6,vocab_size=40,num_key_value_heads=1,max_position_embeddings=128,head_dim=8,tie_word_embeddings=True,rope_theta=10000)
    mx.random.seed(17);model=Model(args);model.eval();mx.eval(model.parameters())
    return Encoder(model,Tokenizer(),max_tokens=64,batch_size=4,token_budget=64,prefix_mode=prefix_mode,prefix_min_tokens=1,prefix_cache_bytes=1024**2)


def test_encoder_right_padding_and_prefix_branches():
    encoder=tiny_encoder();texts=['abc','abcdef','abcxy','abcnopqr']
    full=encoder.encode_many(texts)
    singles={text:encoder.encode_many([text])[text] for text in texts}
    for text in texts:np.testing.assert_allclose(np.array(full[text]),np.array(singles[text]),atol=2e-6,rtol=2e-6)
    encoder.prefix_mode='on';cached=encoder.encode_many(texts,[[texts[0],*texts[1:]]])
    for text in texts:np.testing.assert_allclose(np.array(full[text]),np.array(cached[text]),atol=2e-6,rtol=2e-6)
    prefix=encoder.prefixes[tuple(encoder.tokens('abc'))][0][0]
    before=[np.array(layer.keys) for layer in prefix]
    encoder.encode_many(['abczzzz'],[['abc','abczzzz']])
    for layer,old in zip(prefix,before):np.testing.assert_array_equal(np.array(layer.keys),old)
    assert all(layer.offset==3 for layer in prefix)
    with pytest.raises(ValueError,match='never truncated'):encoder.encode_many(['x'*65])


def test_encoder_matches_torch_qwen_last_token():
    import torch
    from transformers import Qwen3Config,Qwen3Model
    torch.manual_seed(19);config=Qwen3Config(hidden_size=16,num_hidden_layers=2,intermediate_size=32,num_attention_heads=2,num_key_value_heads=1,head_dim=8,vocab_size=40,max_position_embeddings=128,rope_theta=10000,attention_dropout=0.0,rms_norm_eps=1e-6,tie_word_embeddings=True)
    reference=Qwen3Model(config).eval();encoder=tiny_encoder()
    encoder.model.load_weights([('model.'+key,mx.array(value.detach().numpy())) for key,value in reference.state_dict().items()],strict=True)
    texts=['abc','abcdef','xyz'];actual=encoder.encode_many(texts)
    seq=[encoder.tokens(text) for text in texts];length=max(map(len,seq));ids=torch.tensor([s+[0]*(length-len(s)) for s in seq]);mask=ids.ne(0)
    with torch.inference_mode():
        h=reference(input_ids=ids,attention_mask=mask).last_hidden_state
        expected=torch.nn.functional.normalize(h[torch.arange(len(seq)),torch.tensor(list(map(len,seq)))-1].float(),dim=-1).numpy()
    np.testing.assert_allclose(np.stack([np.array(actual[t]) for t in texts]),expected,atol=4e-6,rtol=4e-6)


def test_peft_scaling_transpose_overlay_and_restore(tmp_path):
    import torch
    encoder=tiny_encoder();rng=np.random.default_rng(5);a=rng.normal(size=(2,16)).astype('float32')*.05;b=rng.normal(size=(16,2)).astype('float32')*.05
    config=dict(r=2,lora_alpha=6,bias='none',peft_type='LORA')
    weights,modules=convert_peft({'base_model.model.layers.0.self_attn.q_proj.lora_A.weight':mx.array(a),'base_model.model.layers.0.self_attn.q_proj.lora_B.weight':mx.array(b)},config)
    mx.save_safetensors(str(tmp_path/'adapter.safetensors'),weights)
    spec=dict(file='adapter.safetensors',modules=modules)
    path='model.layers.0.self_attn.q_proj';linear=encoder.base_modules[path];x=rng.normal(size=(2,3,16)).astype('float32')
    with torch.inference_mode():expected=torch.nn.functional.linear(torch.from_numpy(x),torch.from_numpy(np.array(linear.weight)))+torch.from_numpy(x)@torch.from_numpy(a.T)@torch.from_numpy(b.T)*3
    prepared=encoder.prepare_adapter(spec,tmp_path);parent,key=parent_at(encoder.model,path);assert getattr(parent,key) is linear
    encoder.install_adapter(prepared);np.testing.assert_allclose(np.array(getattr(parent,key)(mx.array(x))),expected.numpy(),atol=2e-6,rtol=2e-6)
    encoder.install_adapter(encoder.prepare_adapter(None,tmp_path));assert getattr(parent,key) is linear
    with pytest.raises(ValueError,match='DoRA'):convert_peft({},dict(config,use_dora=True))


class FakeEncoder:
    max_tokens=32;prefix_bytes=0
    def __init__(self):self.calls=0;self.installs=0;self.stats={}
    def prepare_adapter(self,spec,root):return spec
    def install_adapter(self,prepared):self.installs+=1
    def clear_caches(self):self.prefix_bytes=0
    def encode_many(self,texts,prefix_groups=()):
        self.calls+=1;self.stats=dict(prefill_tokens=sum(map(len,texts)),encoder_batches=1,prefix_hits=0,prefix_branches=0)
        out={}
        for text in texts:
            seed=int(hashlib.sha256(text.encode()).hexdigest()[:8],16);a=np.random.default_rng(seed).normal(size=4096).astype('float32');out[text]=mx.array(a/np.linalg.norm(a))
        return out


@pytest.fixture
def sealed_bundles(tmp_path):
    from safetensors.numpy import save_file
    c=HeadConfig(embedding_dim=4096,width=16,layers=1,attention_heads=4);reference=torch_head(c)
    source=tmp_path/'source.safetensors';save_file({k:v.detach().numpy() for k,v in reference.state_dict().items()},str(source))
    first=export_bundle(source,tmp_path/'first',head_config=asdict(c))
    second=export_bundle(source,tmp_path/'second',head_config=asdict(c),provenance={'version':2})
    return first,second,source,c


def test_switch_cache_invalidation_failed_switch_and_output(sealed_bundles):
    first,second,source,c=sealed_bundles;encoder=FakeEncoder();engine=Engine(encoder,first)
    request=[dict(question='Question',choices=['a','b','c']),dict(question='Question',choices=['b','a'])]
    one=engine.predict('Context',request);two=engine.predict('Context',request)
    assert encoder.calls==1 and two['cache']['embedding_misses']==0
    assert one['probabilities']==two['probabilities']
    old_id=one['bundle_id'];engine.switch(second);assert not engine.embeddings and not engine.projections
    new=engine.predict('Context',request);assert new['bundle_id']!=old_id and encoder.calls==2
    installs=encoder.installs
    with (first/'head.safetensors').open('ab') as stream:stream.write(b'tamper')
    with pytest.raises(ValueError,match='checksum'):engine.switch(first)
    assert encoder.installs==installs and engine.info()['bundle_id']==new['bundle_id']
    assert engine.predict('Context',request)['cache']['embedding_misses']==0
    for row in new['probabilities']:assert abs(sum(row)-1)<1e-6


def test_checkpoint_import_verifies_pair_without_optimizer(sealed_bundles,tmp_path):
    first,second,source,c=sealed_bundles;run=tmp_path/'run';run.mkdir();directory=run/'checkpoint-00000001-1234abcd';(directory/'adapter').mkdir(parents=True)
    (directory/'valuehead.safetensors').write_bytes(source.read_bytes())
    # A legitimate Qwen3-8B q_proj adapter; no full base weights needed to import.
    adapter=directory/'adapter';mx.save_safetensors(str(adapter/'adapter_model.safetensors'),{'base_model.model.layers.0.self_attn.q_proj.lora_A.weight':mx.zeros((2,4096)),'base_model.model.layers.0.self_attn.q_proj.lora_B.weight':mx.zeros((4096,2))})
    (adapter/'adapter_config.json').write_text(json.dumps(dict(peft_type='LORA',r=2,lora_alpha=4,bias='none',base_model_name_or_path=BASE,revision=BASE_REVISION)))
    config=dict(base=BASE,base_revision=BASE_REVISION,head=asdict(c),layout='C|CQA',max_tokens=8192,question_version='defined_relationships_v1')
    (directory/'metadata.json').write_text(json.dumps(dict(identity='paired-test',config=config)))
    files={str(path.relative_to(directory)):digest(path) for path in directory.rglob('*') if path.is_file()};files['training.pt']='not-required'
    (run/'latest.json').write_text(json.dumps(dict(identity='paired-test',checkpoint=directory.name,files=files)))
    output=import_checkpoint(run,tmp_path/'imported');manifest=read_bundle(output)
    assert manifest['adapter'] and manifest['layout']=='C|CQA' and not (output/'training.pt').exists()
    (adapter/'adapter_config.json').write_text('{}')
    with pytest.raises(ValueError,match='checksum'):import_checkpoint(run,tmp_path/'bad')


def test_anli_template_matches_training():
    fixture=json.loads((Path(__file__).parent/'fixtures/anli-training-inputs.json').read_text())
    from mac_inference.templates import relationship_question,CHOICES
    for layout in ['CQ|A','C|QA','C|CQA']:
        q,a=decision_texts('Premise',relationship_question('Hypothesis'),CHOICES,layout)
        assert [q,*a]==fixture[layout]


def test_server_registry_rejects_path_traversal(tmp_path):
    from mac_inference.server import bundle_path
    for name in ['../secret','/tmp/x','..','.']:
        with pytest.raises(ValueError):bundle_path(tmp_path,name)


def test_quantized_lora_projection_reuses_packed_base(tmp_path):
    import mlx.nn as nn
    from types import SimpleNamespace
    mx.random.seed(11);linear=nn.Linear(64,64,bias=False);linear.weight=linear.weight.astype(mx.float16)
    quantized=nn.QuantizedLinear.from_linear(linear,group_size=64,bits=4)
    # Use the real adapter validator against a packed 4-bit projection.
    encoder=tiny_encoder();path='model.layers.0.self_attn.q_proj';encoder.base_modules[path]=quantized
    a=mx.random.normal((64,2));b=mx.random.normal((2,64))*.01;x=mx.random.normal((2,3,64)).astype(mx.float16)
    weights={path+'.lora_a':a,path+'.lora_b':b};mx.save_safetensors(str(tmp_path/'adapter.safetensors'),weights)
    prepared=encoder.prepare_adapter(dict(file='adapter.safetensors',modules={path:dict(rank=2,scale=3.0)}),tmp_path)
    wrapper=prepared[0][path];assert wrapper.linear is quantized and wrapper.linear.bits==4
    expected=quantized(x)+(((x.astype(a.dtype)@a)@b)*3).astype(x.dtype)
    np.testing.assert_allclose(np.array(wrapper(x)),np.array(expected),atol=1e-6,rtol=1e-6)


def test_http_predict_switch_and_new_bundle_discovery(sealed_bundles):
    import threading,urllib.request,urllib.error
    from http.server import ThreadingHTTPServer
    from mac_inference.server import make_handler
    first,second,source,c=sealed_bundles;root=first.parent;engine=Engine(FakeEncoder(),first)
    server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(engine,root));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    def call(path,body=None):
        request=urllib.request.Request(f'http://127.0.0.1:{server.server_port}'+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(request,timeout=10) as response:return json.load(response)
    try:
        old=call('/predict',dict(context='C',questions=[dict(question='Q',choices=['A','B'])]))
        switched=call('/switch',dict(model='second'));assert switched['bundle_id']!=old['bundle_id'] and switched['embedding_cache_entries']==0
        after=call('/predict',dict(context='C',questions=[dict(question='Q',choices=['A','B'])]));assert after['bundle_id']==switched['bundle_id']
        export_bundle(source,root/'third',head_config=asdict(c),provenance=dict(version=3))
        assert 'third' in call('/models')['models']
        assert call('/switch',dict(model='third'))['bundle_id']!=switched['bundle_id']
        with pytest.raises(urllib.error.HTTPError) as error:call('/switch',dict(model='../secret'))
        assert error.value.code==400
    finally:server.shutdown();server.server_close();thread.join(timeout=5)


def test_large_prefix_reused_within_request_without_persistent_retention():
    encoder=tiny_encoder(prefix_mode='on');encoder.prefix_cache_bytes=0
    texts=['abc','abcxx','abcyy','abczz','abcqq']
    result=encoder.encode_many(texts,[['abc','abcxx','abcyy'],['abc','abczz','abcqq']])
    assert len(result)==5 and not encoder.prefixes and encoder.prefix_bytes==0
    assert encoder.stats['prefix_hits']==1


def test_prefix_auto_applies_to_three_choice_anli_shape():
    encoder=tiny_encoder(prefix_mode='auto');texts=['abc','abcxx','abcyy','abczz']
    result=encoder.encode_many(texts,[texts]);assert len(result)==4 and encoder.stats['prefix_branches']==3


def test_real_mlx_quantization_setup_with_tiny_public_snapshot(tmp_path,monkeypatch):
    from dataclasses import asdict
    from mlx.utils import tree_flatten
    from transformers import PreTrainedTokenizerFast
    from tokenizers import Tokenizer as BackendTokenizer
    from tokenizers.models import WordLevel
    from tokenizers.pre_tokenizers import Whitespace
    from mlx_lm.models.qwen3 import Model,ModelArgs
    from mac_inference.setup_model import prepare_encoder
    import huggingface_hub
    source=tmp_path/'source';source.mkdir()
    args=ModelArgs(model_type='qwen3',hidden_size=64,num_hidden_layers=1,intermediate_size=128,num_attention_heads=4,rms_norm_eps=1e-6,vocab_size=40,num_key_value_heads=2,max_position_embeddings=128,head_dim=16,tie_word_embeddings=True,rope_theta=10000)
    model=Model(args);mx.save_safetensors(str(source/'model.safetensors'),dict(tree_flatten(model.parameters())))
    (source/'config.json').write_text(json.dumps(asdict(args)))
    backend=BackendTokenizer(WordLevel({'[PAD]':0,'[UNK]':1,'[EOS]':2,**{f't{i}':i for i in range(3,40)}},unk_token='[UNK]'));backend.pre_tokenizer=Whitespace()
    tokenizer=PreTrainedTokenizerFast(tokenizer_object=backend,pad_token='[PAD]',unk_token='[UNK]',eos_token='[EOS]');tokenizer.save_pretrained(source)
    calls=[]
    def snapshot(repo,**kwargs):
        assert repo==BASE and kwargs['revision']==BASE_REVISION and kwargs['token'] is False
        calls.append(repo);return str(source)
    monkeypatch.setattr(huggingface_hub,'snapshot_download',snapshot)
    output=prepare_encoder(tmp_path/'converted');metadata=json.loads((output/'encoder.json').read_text());config=json.loads((output/'config.json').read_text())
    assert calls==[BASE] and metadata['base_revision']==BASE_REVISION
    assert config['quantization']['bits']==4 and config['quantization']['group_size']==64
    for name,checksum in metadata['files'].items():assert digest(output/name)==checksum


@pytest.mark.parametrize('adapted', [False, True])
def test_batched_suffixes_match_full_encoding_without_mutating_prefix(tmp_path,adapted):
    encoder=tiny_encoder(prefix_mode='on');encoder.batch_size=4;encoder.suffix_batch_size=4;encoder.token_budget=128
    if adapted:
        mx.save_safetensors(str(tmp_path/'adapter.safetensors'),{
            'model.layers.0.self_attn.q_proj.lora_a':mx.random.normal((16,2))*.05,
            'model.layers.0.self_attn.q_proj.lora_b':mx.random.normal((2,16))*.05})
        encoder.install_adapter(encoder.prepare_adapter(dict(file='adapter.safetensors',modules={
            'model.layers.0.self_attn.q_proj':dict(rank=2,scale=3)}),tmp_path))
    context='abcdefghijklmnop'
    texts=[context]+[context+'z'*length for length in range(1,10)]
    encoder.prefix_mode='off';expected=encoder.encode_many(texts)
    encoder.prefix_mode='on';actual=encoder.encode_many(texts,[texts]);stats=dict(encoder.stats)
    assert stats['prefix_branches']==9 and stats['encoder_batches']==4
    for text in texts:np.testing.assert_allclose(np.array(actual[text]),np.array(expected[text]),atol=3e-6,rtol=3e-6)
    snapshot=[[np.array(layer.keys),np.array(layer.values),layer.offset]
              for layer in next(iter(encoder.prefixes.values()))[0][0]]
    encoder.encode_many([context+'new'],[[context,context+'new']])
    for layer,(keys,values,offset) in zip(next(iter(encoder.prefixes.values()))[0][0],snapshot):
        np.testing.assert_array_equal(np.array(layer.keys),keys)
        np.testing.assert_array_equal(np.array(layer.values),values)
        assert layer.offset==offset


@pytest.mark.parametrize('layout',['CQ|A','C|QA','C|CQA'])
def test_all_layouts_reuse_prefixes_and_preserve_scores(sealed_bundles,tmp_path,layout):
    from mlx_lm.models.qwen3 import Model,ModelArgs
    first,_,source,c=sealed_bundles
    bundle=export_bundle(source,tmp_path/'contextual',head_config=asdict(c),layout=layout,max_tokens=128)
    args=ModelArgs(model_type='qwen3',hidden_size=4096,num_hidden_layers=1,intermediate_size=32,
                   num_attention_heads=2,rms_norm_eps=1e-6,vocab_size=40,num_key_value_heads=1,
                   max_position_embeddings=128,head_dim=8,tie_word_embeddings=True,rope_theta=10000)
    model=Model(args);model.eval();mx.eval(model.parameters())
    encoder=Encoder(model,Tokenizer(),max_tokens=128,prefix_mode='on',token_budget=256,batch_size=4)
    engine=Engine(encoder,bundle);context='abcdefghijklmnop'
    questions=[dict(question='Question '+str(i),choices=['one','two','three']) for i in range(3)]
    cached=engine.predict(context,questions)
    assert cached['cache']['prefix_branches']>0
    engine.clear_cache();encoder.prefix_mode='off';full=engine.predict(context,questions)
    np.testing.assert_allclose(cached['logits'],full['logits'],atol=3e-5,rtol=3e-5)
    engine.clear_cache();encoder.prefix_mode='on';engine.predict(context,questions)
    changed=[dict(question='New question '+str(i),choices=['one','two','three']) for i in range(3)]
    next_result=engine.predict(context,changed)
    if layout!='C|QA':assert next_result['cache']['prefix_hits']>0
    assert next_result['cache']['prefill_tokens']<full['cache']['prefill_tokens']


def test_projection_batching_preserves_duplicate_choices_without_lru(sealed_bundles):
    first,_,_,_=sealed_bundles
    engine=Engine(FakeEncoder(),first,cache_size=0,head_token_budget=3)
    questions=[dict(question='question',choices=['a','b','a']),dict(question='other',choices=['b','a'])]
    actual=engine.predict('context',questions)
    # Unique role/text projections are computed once even with a disabled LRU.
    assert actual['cache']['projection_misses']==4 and actual['cache']['projection_batches']==2
    assert not engine.embeddings and not engine.projections
    for question,logits in zip(questions,actual['logits']):
        q,a=decision_texts('context',question['question'],question['choices'],'CQ|A')
        features=engine.encoder.encode_many([q,*a])
        expected=engine.head(features[q][None],mx.stack([features[t] for t in a])[None])
        np.testing.assert_allclose(np.array(expected)[0],logits,atol=3e-6,rtol=3e-6)


def test_benchmark_prefix_phase_does_not_claim_embedding_cache_hits(sealed_bundles):
    from mac_inference.benchmark import benchmark
    first,_,_,_=sealed_bundles
    engine=Engine(FakeEncoder(),first)
    report=benchmark(engine,dict(context='Context',questions=[dict(question='Question',choices=['a','b'])]),repeats=2)
    prefix=report['latency']['prefix_only_cached']
    assert prefix['cache']['embedding_misses']==3 and not prefix['fully_cached'] and not prefix['prefix_reused']
    assert len(prefix['cache_runs'])==2
    warm=report['latency']['all_embeddings_and_projections_cached']
    assert warm['fully_cached'] and warm['cache']['projection_batches']==0
