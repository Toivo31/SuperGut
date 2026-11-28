"""MLX port of qwen4b_finetune.head, including exact GELU and FP32 direct term."""
from dataclasses import dataclass
import math
import mlx.core as mx
import mlx.nn as nn


@dataclass(frozen=True)
class HeadConfig:
    embedding_dim: int = 4096
    width: int = 688
    layers: int = 4
    attention_heads: int = 8
    expansion: int = 4

    def __post_init__(self):
        if any(type(x) is not int or x <= 0 for x in self.__dict__.values()):
            raise ValueError('Head dimensions must be positive integers')
        if self.width % self.attention_heads:
            raise ValueError('Head width must divide into attention heads')


class Attention(nn.MultiHeadAttention):
    def __call__(self,queries,keys,values,mask=None):
        q=self.query_proj(queries);k=self.key_proj(keys);v=self.value_proj(values)
        batch,length,_=q.shape;heads=self.num_heads;dimension=q.shape[-1]//heads
        q=q.reshape(batch,length,heads,dimension).transpose(0,2,1,3)
        k=k.reshape(batch,k.shape[1],heads,dimension).transpose(0,2,1,3)
        v=v.reshape(batch,v.shape[1],heads,dimension).transpose(0,2,1,3)
        # Width 688 / 8 heads = 86. Zero-pad to a Metal-friendly 96 without
        # changing the dot product; keep the ORIGINAL 1/sqrt(86) scale.
        padded=96 if dimension==86 else dimension
        if padded!=dimension:
            padding=[(0,0),(0,0),(0,0),(0,padded-dimension)]
            q=mx.pad(q,padding);k=mx.pad(k,padding);v=mx.pad(v,padding)
        value=mx.fast.scaled_dot_product_attention(q,k,v,scale=dimension**-.5,mask=mask)
        value=value[...,:dimension].transpose(0,2,1,3).reshape(batch,length,heads*dimension)
        return self.out_proj(value)


class Block(nn.Module):
    def __init__(self, config):
        super().__init__()
        d = config.width
        self.attention_norm = nn.LayerNorm(d, eps=1e-5)
        self.attention = Attention(d, config.attention_heads, bias=True)
        self.mlp_norm = nn.LayerNorm(d, eps=1e-5)
        self.mlp_in = nn.Linear(d, config.expansion*d)
        self.mlp_out = nn.Linear(config.expansion*d, d)

    def __call__(self, x):
        h = self.attention_norm(x)
        x = x + self.attention(h, h, h)
        return x + self.mlp_out(nn.gelu(self.mlp_in(self.mlp_norm(x))))


class ValueHead(nn.Module):
    def __init__(self, config=HeadConfig()):
        super().__init__()
        self.config = config
        d = config.width
        self.context_projection = nn.Linear(config.embedding_dim, d)
        self.choice_projection = nn.Linear(config.embedding_dim, d)
        self.fusion = nn.Linear(3*d, d)
        self.blocks = [Block(config) for _ in range(config.layers)]
        self.output_norm = nn.LayerNorm(d, eps=1e-5)
        self.scorer_in = nn.Linear(d, d)
        self.scorer_out = nn.Linear(d, 1)

    def score_projected(self, context, choices):
        if context.ndim != 2 or choices.ndim != 3 or context.shape[0] != choices.shape[0]:
            raise ValueError('Expected projected context [B,D] and choices [B,N,D]')
        if choices.shape[1] < 1 or context.shape[-1] != self.config.width or choices.shape[-1] != self.config.width:
            raise ValueError('Invalid projected feature dimensions')
        expanded = mx.broadcast_to(context[:, None, :], choices.shape)
        h = nn.gelu(self.fusion(mx.concatenate([expanded, choices, expanded*choices], axis=-1)))
        for block in self.blocks:
            h = block(h)
        direct = mx.sum(context.astype(mx.float32)[:, None, :] * choices.astype(mx.float32), axis=-1) / math.sqrt(self.config.width)
        return direct + self.scorer_out(nn.gelu(self.scorer_in(self.output_norm(h)))).squeeze(-1).astype(mx.float32)

    def __call__(self, context, choices):
        if context.shape[-1] != self.config.embedding_dim or choices.shape[-1] != self.config.embedding_dim:
            raise ValueError('Embedding width differs from trained head')
        dtype = self.context_projection.weight.dtype
        return self.score_projected(self.context_projection(context.astype(dtype)), self.choice_projection(choices.astype(dtype)))


def convert_pytorch_weights(source, config):
    """Split PyTorch's packed QKV projections; reject missing/extra tensors."""
    source = dict(source)
    output = {}
    def move(old, new):
        if old not in source:
            raise ValueError('Missing head tensor: '+old)
        output[new] = source.pop(old)
    for name in ['context_projection', 'choice_projection', 'output_norm']:
        for suffix in ['weight', 'bias']:
            move(f'{name}.{suffix}', f'{name}.{suffix}')
    for old, new in [('fusion.0','fusion'),('scorer.0','scorer_in'),('scorer.2','scorer_out')]:
        for suffix in ['weight','bias']:
            move(f'{old}.{suffix}',f'{new}.{suffix}')
    for i in range(config.layers):
        prefix=f'blocks.{i}'
        for name in ['attention_norm','mlp_norm','attention.out_proj']:
            for suffix in ['weight','bias']:
                move(f'{prefix}.{name}.{suffix}',f'{prefix}.{name}.{suffix}')
        for old,new in [('mlp.0','mlp_in'),('mlp.2','mlp_out')]:
            for suffix in ['weight','bias']:
                move(f'{prefix}.{old}.{suffix}',f'{prefix}.{new}.{suffix}')
        for suffix in ['weight','bias']:
            key=f'{prefix}.attention.in_proj_{suffix}'
            if key not in source:raise ValueError('Missing head tensor: '+key)
            packed=source.pop(key)
            if packed.shape[0] != 3*config.width:raise ValueError('Packed QKV shape differs')
            for target,value in zip(['query_proj','key_proj','value_proj'],mx.split(packed,3,axis=0)):
                output[f'{prefix}.attention.{target}.{suffix}']=value
    if source:raise ValueError('Unexpected head tensors: '+', '.join(sorted(source)))
    # MLX's strict loader also checks all shapes against this architecture.
    model=ValueHead(config)
    model.load_weights(list(output.items()),strict=True)
    return output
