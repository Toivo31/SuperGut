"""Parameter registry for the DM dynamics: every number with a label (S, S-dir, U, D) and a source.

Mechanisms call P(name) instead of hard-coding numbers, so `used()` lists what a run actually read and the
export can show each value next to its label.
"""
import json
import os

LABELS = {"S": "sourced", "S-dir": "sourced direction, design size", "U": "literature lead, not verified",
          "D": "design value"}
_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "dm_params.json")
_REG = {k: v for k, v in json.load(open(_PATH)).items() if not k.startswith("_")}
_USED = set()


def P(name):
    e = _REG[name]
    if e.get("label") not in LABELS:
        raise KeyError(f"parameter {name!r} has no valid label")
    _USED.add(name)
    return e["value"]


def registry():
    return _REG


def used():
    return {k: _REG[k] for k in sorted(_USED)}
