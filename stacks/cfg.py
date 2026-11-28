#!/usr/bin/env python3
"""Print one value from the project's factory.json: cfg.py <dotted.key> [default].
Lists print one item per line. The project root is $FACTORY_ROOT or the current directory."""
import json
import os
import sys

root = os.environ.get("FACTORY_ROOT") or os.getcwd()
try:
    v = json.load(open(os.path.join(root, "factory.json")))
except OSError:
    sys.exit(f"no factory.json in {root} (run from the project root or set FACTORY_ROOT)")
for k in sys.argv[1].split("."):
    if isinstance(v, dict) and k in v:
        v = v[k]
    elif len(sys.argv) > 2:
        print(sys.argv[2])
        sys.exit(0)
    else:
        sys.exit(f"factory.json has no {sys.argv[1]}")
print("\n".join(map(str, v)) if isinstance(v, list) else v)
