"""CUDA CALM service: exact paired LoRA/head, no vocabulary generation or truncation."""
import argparse
from collections import OrderedDict
import json
import os
from pathlib import Path
import threading
import time

os.environ.setdefault('HF_HUB_DISABLE_IMPLICIT_TOKEN', '1')

import torch
import torch.nn.functional as F

from mac_inference.reference_head import HeadConfig, ValueHead
from mac_inference.server import serve

REPO = 'Toivo31/Project-CALM'
REVISION = '9876d863e3937d25a753b920a8fcaa4d18de6c2a'


def serialize(context, question, choices, layout):
    def join(*parts):
        return '\n\n'.join(p for p in parts if p)
    if layout == 'CQ|A':
        return join(context, question), choices
    if layout == 'C|QA':
        return context, [join(question, c) for c in choices]
    if layout == 'C|CQA':
        return context, [join(context, question, c) for c in choices]
    raise ValueError('Unsupported checkpoint layout')


class Engine:
    def __init__(self, encoder, tokenizer, head, config, bundle_id, cache_size=2048):
        self.encoder, self.tokenizer, self.head = encoder, tokenizer, head
        self.config, self.bundle_id = config, bundle_id
        self.cache_size = cache_size
        self.embeddings = OrderedDict()
        self.lock = threading.RLock()
        self.device = next(encoder.parameters()).device

    @classmethod
    def load(cls):
        from huggingface_hub import hf_hub_download, snapshot_download
        from peft import PeftModel
        from safetensors.torch import load_file
        from transformers import AutoModel, AutoTokenizer
        if not torch.cuda.is_available():
            raise RuntimeError('This deployment needs a CUDA GPU')
        # Resolve no mutable release pointers during a paid experiment.
        directory = Path(snapshot_download(REPO, revision=REVISION, token=False,
            allow_patterns=['pytorch/broad-step400/*', 'bundles/broad-step400/bundle.json']))
        native = directory / 'pytorch/broad-step400'
        config = json.loads((native / 'head_config.json').read_text())
        manifest = json.loads((directory / 'bundles/broad-step400/bundle.json').read_text())
        tokenizer = AutoTokenizer.from_pretrained(config['base'], revision=config['base_revision'], token=False)
        # Full BF16 fits a 24 GB 3090 at batch size one. Avoid a new quantizer.
        encoder = AutoModel.from_pretrained(config['base'], revision=config['base_revision'],
            torch_dtype=torch.bfloat16, device_map={'': 'cuda:0'}, attn_implementation='sdpa', token=False)
        encoder = PeftModel.from_pretrained(encoder, str(native / 'adapter'), is_trainable=False)
        encoder.eval()
        head = ValueHead(HeadConfig(**config['head']))
        head.load_state_dict(load_file(str(native / 'valuehead.safetensors')), strict=True)
        head = head.to('cuda:0').eval()
        return cls(encoder, tokenizer, head, config, manifest['bundle_id'])

    def info(self):
        with self.lock:
            return {'backend': 'pytorch', 'device': str(self.device), 'bundle_id': self.bundle_id,
                    'revision': REVISION, 'layout': self.config['layout'],
                    'max_tokens': self.config['max_tokens'], 'embedding_cache_entries': len(self.embeddings),
                    'prefix_cache_enabled': False}

    def clear_cache(self):
        with self.lock:
            self.embeddings.clear()

    def switch(self, directory):
        raise ValueError('This experiment pins one paired checkpoint; restart to change it')

    def encode(self, text):
        if text in self.embeddings:
            self.embeddings.move_to_end(text)
            return self.embeddings[text], True, 0
        tokens = self.tokenizer.encode(text, add_special_tokens=False)
        if not 1 <= len(tokens) <= self.config['max_tokens']:
            raise ValueError(f'Input has {len(tokens)} tokens; limit {self.config["max_tokens"]}; no truncation')
        ids = torch.tensor([tokens], device=self.device)
        hidden = self.encoder(input_ids=ids, use_cache=False, return_dict=True).last_hidden_state
        # Last real token, after model's final RMSNorm, then L2 normalization.
        value = F.normalize(hidden[0, -1].float(), dim=-1)
        if self.cache_size:
            self.embeddings[text] = value
            while len(self.embeddings) > self.cache_size:
                self.embeddings.popitem(last=False)
        return value, False, len(tokens)

    @torch.inference_mode()
    def predict(self, context, questions):
        with self.lock:
            start = time.perf_counter()
            if not isinstance(context, str) or not isinstance(questions, list) or not 1 <= len(questions) <= 128:
                raise ValueError('Expected a string context and 1..128 questions')
            prepared = []
            for item in questions:
                question, choices = item.get('question', ''), item.get('choices')
                if not isinstance(question, str) or not isinstance(choices, list) or not 2 <= len(choices) <= 128:
                    raise ValueError('Each question needs 2..128 choices')
                if not all(isinstance(c, str) and c.strip() for c in choices):
                    raise ValueError('Choices must be nonempty strings')
                q, answers = serialize(context, question, choices, self.config['layout'])
                if not q.strip():
                    raise ValueError('Context plus question is empty')
                prepared.append((q, answers))
            # Validate all token lengths before doing any GPU work.
            texts = dict.fromkeys(t for q, answers in prepared for t in [q, *answers])
            for text in texts:
                if not 1 <= len(self.tokenizer.encode(text, add_special_tokens=False)) <= self.config['max_tokens']:
                    raise ValueError('Input exceeds checkpoint token limit; no truncation')
            features, hits, misses, tokens = {}, 0, 0, 0
            for text in texts:
                feature, hit, count = self.encode(text)
                features[text] = feature
                hits += int(hit)
                misses += int(not hit)
                tokens += count
            if self.device.type == 'cuda':
                torch.cuda.synchronize()
            encoded = time.perf_counter()
            rows, logits = [], []
            for q, answers in prepared:
                scores = self.head(features[q][None], torch.stack([features[a] for a in answers])[None])[0]
                if not torch.isfinite(scores).all():
                    raise RuntimeError('Non-finite CALM scores')
                logits.append(scores.float().cpu().tolist())
                rows.append(torch.softmax(scores.float(), -1).cpu().tolist())
            done = time.perf_counter()
            return dict(self.info(), probabilities=rows, logits=logits,
                        timing_ms={'encoding': 1000*(encoded-start), 'head': 1000*(done-encoded), 'total': 1000*(done-start)},
                        cache={'embedding_hits': hits, 'embedding_misses': misses, 'prefill_tokens': tokens,
                               'prefix_hits': 0, 'prefix_branches': 0})

    def rank(self, state, choices, question=''):
        return self.predict(state, [{'question': question, 'choices': choices}])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    serve(Engine.load(), 'bundles', port=args.port)
