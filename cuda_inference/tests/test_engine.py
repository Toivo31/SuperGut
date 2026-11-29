import pytest
import torch
from transformers import Qwen3Config, Qwen3Model

from cuda_inference.server import Engine, serialize
from mac_inference.reference_head import HeadConfig, ValueHead


class Tokenizer:
    def encode(self, text, add_special_tokens=False):
        return [3 + ord(c) % 50 for c in text]


def engine():
    torch.manual_seed(1)
    cfg = Qwen3Config(vocab_size=64, hidden_size=32, intermediate_size=48,
                     num_hidden_layers=1, num_attention_heads=4, num_key_value_heads=2, head_dim=8)
    encoder = Qwen3Model(cfg).eval()
    head = ValueHead(HeadConfig(embedding_dim=32, width=16, layers=1, attention_heads=4)).eval()
    return Engine(encoder, Tokenizer(), head, {'layout': 'C|CQA', 'max_tokens': 128}, 'tiny-test')


def test_serialization_preserves_training_layout():
    assert serialize('c', 'q', ['a','b'], 'C|CQA') == ('c', ['c\n\nq\n\na', 'c\n\nq\n\nb'])
    assert serialize('c', 'q', ['a','b'], 'CQ|A') == ('c\n\nq', ['a','b'])


def test_real_tiny_encoder_head_cache_and_candidate_order():
    e = engine()
    qs = [{'question': 'q', 'choices': ['one','two','three']}]
    cold = e.predict('context', qs)
    warm = e.predict('context', qs)
    assert cold['cache']['embedding_misses'] == 4
    assert warm['cache']['embedding_hits'] == 4 and warm['cache']['prefill_tokens'] == 0
    assert cold['probabilities'] == warm['probabilities']
    reverse = e.predict('context', [{'question': 'q', 'choices': ['three','two','one']}])
    assert reverse['probabilities'][0] == pytest.approx(cold['probabilities'][0][::-1], abs=1e-6)
    e.clear_cache()
    assert not e.embeddings


def test_oversized_input_rejected_before_encoding():
    e = engine()
    with pytest.raises(ValueError, match='token limit'):
        e.predict('x'*129, [{'question':'q','choices':['a','b']}])
    assert not e.embeddings
