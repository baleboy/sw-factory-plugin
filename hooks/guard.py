#!/usr/bin/env python3
"""Holdout guard: a PreToolUse hook that enforces who may read what in a factory project.

- The builder may not read the holdout: the paths listed under "holdout" in factory.json
  (the scenarios, the scorer's tests, the run folders with the scorer's private reports).
- The judges (scorer, UX reviewer, usability reviewer) may not read the product's code:
  everything under paths.product except the entries in "judges_may_read".

Other agents, and the main session (the orchestrator), are not restricted.
Read, Grep and Glob are checked by path. Bash is checked for the builder only, by looking
for holdout paths in the command text: a heuristic, not a sandbox.

The hook finds factory.json by walking up from the session's working directory. Outside a
factory project it does nothing.
"""
import json
import os
import sys

ROLES = {"factory-builder": "builder", "factory-scorer": "judge",
         "factory-ux-reviewer": "judge", "factory-usability-reviewer": "judge"}


def find_config(start):
    d = os.path.abspath(start or ".")
    while True:
        f = os.path.join(d, "factory.json")
        if os.path.isfile(f):
            return d, f
        parent = os.path.dirname(d)
        if parent == d:
            return None, None
        d = parent


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


def inside(path, base):
    path, base = os.path.realpath(path), os.path.realpath(base)
    return path == base or path.startswith(base + os.sep)


def main():
    try:
        ev = json.load(sys.stdin)
    except ValueError:
        return
    agent = str(ev.get("agent_type") or "")
    role = next((r for name, r in ROLES.items() if agent == name or agent.endswith(":" + name)), None)
    if not role:
        return
    root, cfg_path = find_config(ev.get("cwd"))
    if not cfg_path:
        return
    try:
        cfg = json.load(open(cfg_path))
    except (OSError, ValueError):
        return
    tool, inp = ev.get("tool_name", ""), ev.get("tool_input") or {}
    cwd = ev.get("cwd") or root
    abs_ = lambda p: os.path.join(root, p)

    if tool in ("Read", "Grep", "Glob"):
        target = inp.get("file_path") or inp.get("path") or cwd
        target = target if os.path.isabs(target) else os.path.join(cwd, target)
        if role == "builder":
            for h in cfg.get("holdout", []):
                if inside(target, abs_(h)):
                    deny(f"The builder may not read the holdout ({h}). Work from the spec in your inputs.")
        else:
            product = cfg.get("paths", {}).get("product")
            if product and inside(target, abs_(product)):
                if not any(inside(target, abs_(a)) for a in cfg.get("judges_may_read", [])):
                    deny(f"Judges may not read the product's code ({product}). Use the interface document.")
    elif tool == "Bash" and role == "builder":
        cmd = str(inp.get("command", ""))
        for h in cfg.get("holdout", []):
            if h.rstrip("/") in cmd or abs_(h) in cmd:
                deny(f"The builder may not touch the holdout ({h}).")


if __name__ == "__main__":
    main()
