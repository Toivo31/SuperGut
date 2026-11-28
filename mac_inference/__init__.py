"""Apple Silicon serving for the Qwen3-8B + 30M decision head."""
__version__ = '0.1.0'


def load_engine(*args, **kwargs):
    from .engine import Engine
    return Engine.load(*args, **kwargs)
