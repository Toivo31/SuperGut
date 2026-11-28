"""One-time pinned base conversion and scoped private-head download."""
import json,os,stat
from pathlib import Path
from .bundles import BASE,BASE_REVISION,BASE_HEAD_SHA256,digest,export_bundle


def prepare_encoder(output):
    os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
    from huggingface_hub import snapshot_download
    from mlx_lm.convert import convert
    output=Path(output)
    source=snapshot_download(BASE,revision=BASE_REVISION,token=False,allow_patterns=['*.json','*.safetensors','*.jinja','*.txt','*.model','README.md'])
    convert(str(source),mlx_path=str(output),quantize=True,q_group_size=64,q_bits=4,q_mode='affine',dtype='float16',trust_remote_code=False)
    files={str(path.relative_to(output)):digest(path) for path in sorted(output.rglob('*')) if path.is_file() and '.cache' not in path.parts}
    metadata=dict(schema_version=1,base=BASE,base_revision=BASE_REVISION,quantization=dict(bits=4,group_size=64,mode='affine'),pooling='L2-normalized last real token after final RMSNorm',files=files)
    (output/'encoder.json').write_text(json.dumps(metadata,indent=2)+'\n')
    return output


def scoped_bucket_api(token_file):
    from huggingface_hub import HfApi
    import tempfile
    token_file=Path(token_file).expanduser()
    if not token_file.is_file() or stat.S_IMODE(token_file.stat().st_mode)&0o077:raise ValueError('Token file must be owner-only')
    api=HfApi(token=token_file.read_text().strip());access=api.whoami().get('auth',{}).get('accessToken',{})
    fine=access.get('fineGrained',{})
    if access.get('role')!='fineGrained' or fine.get('global') or fine.get('canReadGatedRepos'):raise ValueError('Use a bucket-scoped fine-grained token')
    allowed=False
    for entry in fine.get('scoped',[]):
        scopes=set(entry.get('permissions',[]));entity=entry.get('entity',{})
        if not scopes:continue
        if entity.get('type')!='bucket' or entity.get('name')!='Toivo31/CLM_distillery' or not scopes<={'repo.access.read','repo.content.read','repo.write'}:raise ValueError('Unexpected token scope')
        allowed=allowed or 'repo.content.read' in scopes
    if not allowed:raise ValueError('Missing bucket read permission')
    return api


def fetch_base_head(token_file,output):
    import tempfile
    api=scoped_bucket_api(token_file)
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'head.safetensors'
        api.download_bucket_files('Toivo31/CLM_distillery',[('midtrain-1m-hardneg/step-1000000/width-688.safetensors',path)],raise_on_missing_files=True)
        if digest(path)!=BASE_HEAD_SHA256:raise ValueError('Pretrained head SHA256 differs')
        return export_bundle(path,output,provenance=dict(bucket='Toivo31/CLM_distillery',source='midtrain-1m-hardneg/step-1000000/width-688.safetensors',source_sha256=BASE_HEAD_SHA256))


def fetch_checkpoint(token_file,prefix,output,*,head_dtype='float32'):
    import re,tempfile
    from .bundles import import_checkpoint
    if not isinstance(prefix,str) or not prefix or prefix.startswith('/') or '..' in Path(prefix).parts:raise ValueError('Invalid bucket prefix')
    prefix=prefix.rstrip('/');api=scoped_bucket_api(token_file)
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp);api.download_bucket_files('Toivo31/CLM_distillery',[(prefix+'/latest.json',root/'latest.json')],raise_on_missing_files=True)
        pointer=json.loads((root/'latest.json').read_text());name=pointer['checkpoint']
        if not re.fullmatch(r'checkpoint-\d{8,}-[0-9a-f]{8}',name):raise ValueError('Invalid checkpoint pointer')
        needed=['metadata.json','valuehead.safetensors','adapter/adapter_config.json','adapter/adapter_model.safetensors']
        for filename in needed:
            if filename not in pointer['files']:raise ValueError('Missing inference artifact in pointer: '+filename)
            (root/name/filename).parent.mkdir(parents=True,exist_ok=True)
        api.download_bucket_files('Toivo31/CLM_distillery',[(prefix+'/'+name+'/'+filename,root/name/filename) for filename in needed],raise_on_missing_files=True)
        return import_checkpoint(root,output,head_dtype=head_dtype)
