"""Optional calibration mode (strategy layer off). Not imported by the simulation itself.

Use: python calibrate.py --data-dir <vireon-data>   (see docs/calibration.md)
Nothing here changes DEFAULT_CONFIG, the engine, or default run outputs.
"""
from .data import load_vireon, synthetic_dataset, MONTHS, TRAIN, TEST
from .model import DEFAULTS, PARAMS, replay, solve_wedge
from .fit import fit, evaluate, run_calibration
