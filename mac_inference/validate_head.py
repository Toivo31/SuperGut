"""Optional PyTorch/MLX arithmetic check on safetensors; never load optimizer pickle."""
import argparse,json,platform
from pathlib import Path
import numpy as np
import mlx.core as mx
from .bundles import read_bundle,digest
from .head import HeadConfig,ValueHead


def validate(source,bundle,seed=23):
    import torch
    from safetensors.torch import load_file
    # Test-only reference; production serving does not require PyTorch.
    from mac_inference.reference_head import ValueHead as Reference,HeadConfig as ReferenceConfig
    manifest=read_bundle(bundle);config=manifest['head']['config'];reference=Reference(ReferenceConfig(**config)).eval()
    reference.load_state_dict(load_file(str(source)))
    head=ValueHead(HeadConfig(**config));head.load_weights(str(Path(bundle)/manifest['head']['file']),strict=True);head.eval()
    rng=np.random.default_rng(seed);rows=[]
    for count in [2,3,16,32]:
        dim=config['embedding_dim'];q=rng.normal(size=(4,dim)).astype('float32');a=rng.normal(size=(4,count,dim)).astype('float32')
        q/=np.linalg.norm(q,axis=-1,keepdims=True);a/=np.linalg.norm(a,axis=-1,keepdims=True)
        with torch.inference_mode():expected=reference(torch.from_numpy(q),torch.from_numpy(a)).numpy();probabilities=torch.softmax(torch.from_numpy(expected),-1).numpy()
        actual=np.array(head(mx.array(q),mx.array(a)));probs=np.array(mx.softmax(mx.array(actual),-1))
        row=dict(candidates=count,questions=4,max_logit_error=float(np.abs(actual-expected).max()),max_probability_error=float(np.abs(probs-probabilities).max()),argmax_matches=int((actual.argmax(-1)==expected.argmax(-1)).sum()));rows.append(row)
        if not np.allclose(actual,expected,atol=2e-3,rtol=2e-4) or row['argmax_matches']!=4:raise AssertionError(row)
    return dict(platform=platform.platform(),metal_available=mx.metal.is_available(),head_source_sha256=digest(source),bundle_id=manifest['bundle_id'],head_parameters=sum(p.numel() for p in reference.parameters()),head_parity=rows,mac_performance_measured=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--pytorch-head',required=True);p.add_argument('--bundle',required=True);p.add_argument('--output');a=p.parse_args()
    result=validate(a.pytorch_head,a.bundle);text=json.dumps(result,indent=2)
    if a.output:Path(a.output).write_text(text+'\n')
    print(text)


if __name__=='__main__':main()
