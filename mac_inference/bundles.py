"""Sealed inference bundles, including paired PEFT adapters. Never load pickle."""
import hashlib,json,math,re,shutil
from dataclasses import asdict
from pathlib import Path

BASE='Qwen/Qwen3-8B'
BASE_REVISION='b968826d9c46dd6066d109eabc6255188de91218'
BASE_HEAD_SHA256='740538ee7c45111e8cb8e377f5aeb71c57ceb5bbcfcbc3cf9ab76feab33cd870'
PROJECTIONS={'self_attn.q_proj','self_attn.k_proj','self_attn.v_proj','self_attn.o_proj','mlp.gate_proj','mlp.up_proj','mlp.down_proj'}


def digest(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def safe_file(root,name):
    root=Path(root).resolve();relative=Path(name)
    if relative.is_absolute() or '..' in relative.parts:raise ValueError('Unsafe artifact path')
    result=(root/relative).resolve()
    if not result.is_relative_to(root) or not result.is_file():raise ValueError('Missing or escaping artifact: '+name)
    return result


def read_bundle(directory):
    root=Path(directory).resolve()
    if (root/'IMPORT_FAILED').exists():raise ValueError('Bundle import did not complete')
    data=json.loads((root/'bundle.json').read_text())
    identity=data.pop('bundle_id',None)
    if data.get('schema_version')!=1 or identity!=hashlib.sha256(canonical(data)).hexdigest():raise ValueError('Invalid bundle identity')
    data['bundle_id']=identity
    if data['base']!=BASE or data['base_revision']!=BASE_REVISION:raise ValueError('Bundle requires a different encoder')
    if data['layout'] not in {'CQ|A','C|QA','C|CQA'}:raise ValueError('Unsupported input layout')
    if type(data['max_tokens']) is not int or not 1<=data['max_tokens']<=32768:raise ValueError('Invalid token limit')
    if data['head']['config']['embedding_dim']!=4096:raise ValueError('Head must use Qwen3-8B 4096-D embeddings')
    for spec in [data['head'],data.get('adapter')]:
        if spec and digest(safe_file(root,spec['file']))!=spec['sha256']:raise ValueError('Artifact checksum mismatch: '+spec['file'])
    return data


def convert_peft(weights,config):
    """HF PEFT A[r,in]/B[out,r] -> MLX A[in,r]/B[r,out]."""
    if config.get('peft_type','LORA')!='LORA':raise ValueError('Only LoRA adapters are supported')
    if config.get('bias','none')!='none' or config.get('lora_bias') or config.get('modules_to_save'):
        raise ValueError('Adapters with saved base modules or trainable bias are not supported')
    if config.get('fan_in_fan_out') or config.get('use_dora') or config.get('rank_pattern') or config.get('alpha_pattern'):
        raise ValueError('DoRA, transposed base layers, and per-layer rank/alpha patterns are unsupported')
    rank=config['r'];alpha=config['lora_alpha']
    if type(rank) is not int or rank<1 or not math.isfinite(alpha) or alpha<=0:raise ValueError('Invalid LoRA rank/alpha')
    scale=alpha/(math.sqrt(rank) if config.get('use_rslora') else rank)
    pattern=re.compile(r'(?:base_model\.model\.)?(?:model\.)?layers\.(\d+)\.(self_attn|mlp)\.([a-z_]+)\.lora_([AB])(?:\.default)?\.weight')
    output={};modules={}
    for key,value in weights.items():
        match=pattern.fullmatch(key)
        if not match:raise ValueError('Unsupported adapter tensor: '+key)
        index,part,projection,side=match.groups()
        if int(index)>=36 or part+'.'+projection not in PROJECTIONS:raise ValueError('Unsupported adapter target: '+key)
        if value.ndim!=2 or (side=='A' and value.shape[0]!=rank) or (side=='B' and value.shape[1]!=rank):raise ValueError('LoRA rank/shape mismatch: '+key)
        path=f'model.layers.{index}.{part}.{projection}'
        destination=path+'.lora_'+side.lower()
        if destination in output:raise ValueError('Duplicate adapter target')
        output[destination]=value.T
        modules[path]=dict(rank=rank,scale=scale)
    if not output:raise ValueError('Empty adapter')
    for path in modules:
        if path+'.lora_a' not in output or path+'.lora_b' not in output:raise ValueError('Incomplete LoRA pair: '+path)
    return output,modules


def export_bundle(head_file,output,*,head_config=None,adapter_directory=None,layout='CQ|A',max_tokens=2048,provenance=None,head_dtype='float32'):
    import mlx.core as mx
    from .head import HeadConfig,convert_pytorch_weights
    if head_dtype not in {'float32','float16'}:raise ValueError('Invalid head dtype')
    config=HeadConfig(**(head_config or {}));output=Path(output)
    if output.exists():raise FileExistsError('Use a new bundle directory: '+str(output))
    if config.embedding_dim!=4096:raise ValueError('Only the trained Qwen3-8B embedding space is supported')
    converted=convert_pytorch_weights(mx.load(str(head_file)),config)
    converted={k:v.astype(getattr(mx,head_dtype)) for k,v in converted.items()}
    adapter=None;adapter_weights=None
    if adapter_directory:
        root=Path(adapter_directory);peft=json.loads((root/'adapter_config.json').read_text())
        if peft.get('revision') not in (None,BASE_REVISION):raise ValueError('PEFT adapter base revision differs')
        name=peft.get('base_model_name_or_path','')
        if name and name!=BASE and not Path(name).is_absolute():raise ValueError('PEFT adapter base model differs')
        adapter_weights,modules=convert_peft(mx.load(str(root/'adapter_model.safetensors')),peft)
        adapter=dict(file='adapter.safetensors',modules=modules,source_config=peft)
    output.mkdir(parents=True)
    try:
        mx.save_safetensors(str(output/'head.safetensors'),converted)
        spec=dict(file='head.safetensors',sha256=digest(output/'head.safetensors'),config=asdict(config),dtype=head_dtype)
        if adapter is not None:
            mx.save_safetensors(str(output/'adapter.safetensors'),adapter_weights);adapter['sha256']=digest(output/'adapter.safetensors')
        manifest=dict(schema_version=1,base=BASE,base_revision=BASE_REVISION,head=spec,adapter=adapter,layout=layout,max_tokens=max_tokens,provenance=provenance or {})
        manifest['bundle_id']=hashlib.sha256(canonical(manifest)).hexdigest()
        temporary=output/'.bundle.json.incomplete'
        temporary.write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n');temporary.replace(output/'bundle.json')
        read_bundle(output)
    except BaseException:
        # Leave failed imports visibly incomplete; never activate a partial bundle.
        (output/'IMPORT_FAILED').touch();raise
    return output


def import_checkpoint(run_directory,output,*,head_dtype='float32'):
    root=Path(run_directory);pointer=json.loads((root/'latest.json').read_text());name=pointer['checkpoint']
    if not re.fullmatch(r'checkpoint-\d{8,}-[0-9a-f]{8}',name):raise ValueError('Invalid checkpoint pointer')
    directory=root/name
    needed=['metadata.json','valuehead.safetensors','adapter/adapter_config.json','adapter/adapter_model.safetensors']
    for name in needed:
        if name not in pointer['files'] or digest(safe_file(directory,name))!=pointer['files'][name]:raise ValueError('Checkpoint checksum mismatch: '+name)
    metadata=json.loads((directory/'metadata.json').read_text())
    if metadata['identity']!=pointer['identity']:raise ValueError('Paired checkpoint identity differs')
    config=metadata['config']
    if config['base']!=BASE or config['base_revision']!=BASE_REVISION:raise ValueError('Checkpoint base differs')
    return export_bundle(directory/'valuehead.safetensors',output,head_config=config['head'],adapter_directory=directory/'adapter',layout=config['layout'],max_tokens=config['max_tokens'],head_dtype=head_dtype,provenance=dict(checkpoint=pointer['checkpoint'],identity=pointer['identity'],question_version=config.get('question_version'),source_files={name:pointer['files'][name] for name in needed}))
