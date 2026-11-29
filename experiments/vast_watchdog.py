"""Local emergency timeout for one explicitly owned experiment instance."""
import argparse
import json
from pathlib import Path
import subprocess
import time

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('instance', type=int)
    parser.add_argument('--deadline', type=float, required=True)
    parser.add_argument('--state', required=True)
    args = parser.parse_args()
    state = Path(args.state)
    while time.time() < args.deadline:
        try:
            if state.exists() and json.loads(state.read_text()).get('destroyed'):
                raise SystemExit(0)
        except (OSError, json.JSONDecodeError):
            pass
        time.sleep(min(30, max(0, args.deadline-time.time())))
    for attempt in range(5):
        result = subprocess.run(['vastai', 'destroy', 'instance', str(args.instance), '--yes', '--raw'],
                                capture_output=True, text=True, timeout=45)
        print(json.dumps({'instance': args.instance, 'timeout_destroy_returncode': result.returncode,
                          'response': result.stdout[:500]}), flush=True)
        if result.returncode == 0:
            break
        time.sleep(10)
