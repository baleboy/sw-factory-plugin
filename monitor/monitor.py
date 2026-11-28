#!/usr/bin/env python3
"""Factory monitor.

Serves the isometric factory view and a read-only /state snapshot that the
page polls. Reads only what the factory already writes: state.json, the run
folders, file modification times, and the Claude Code transcripts of the
run's agents (for what the builder is doing right now). Changes nothing.

    python3 monitor.py --root /path/to/project      # then open http://127.0.0.1:8765
    python3 monitor.py --root . --port 9000

The project root holds factory.json, which names the factory folder (state.json, runs/)
and the product repository.

The snapshot carries counts, verdicts and the builder's own action lines.
The scorer's actions are reduced to generic words and no log text is sent,
so nothing from the holdout is exposed on the port.
"""
import argparse
import datetime
import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVIEW_ACTIVE_SECONDS = 180  # a review folder touched this recently counts as "reviewer at work"

_cache = {}
_last_good = {"error": "state.json not read yet"}
PROJECT = {}  # root and product paths, from factory.json (set in main)


def cached(key, ttl, fn):
    hit = _cache.get(key)
    now = time.time()
    if hit and now - hit[0] < ttl:
        return hit[1]
    value = fn()
    _cache[key] = (now, value)
    return value


def newest_mtime(root, skip=(), top_only=False):
    """Newest modification time under root, or 0 if there is nothing."""
    newest = 0.0
    try:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in skip and not d.endswith(".xcresult")]
            for name in filenames:
                try:
                    newest = max(newest, os.path.getmtime(os.path.join(dirpath, name)))
                except OSError:
                    pass
            if top_only:
                break
    except OSError:
        pass
    return newest


def read_tail(path, size=60000):
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - size))
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def gate_verdict(log):
    if not log.exists():
        return "off"
    text = read_tail(log)
    if re.search(r"TEST FAILED|BUILD FAILED|Test run with .* failed", text):
        return "fail"
    if re.search(r"TEST SUCCEEDED|Test run with .* passed", text):
        return "pass"
    return "run"


def scorer_counts(run):
    """Passed and failed test counts from the newest scorer log in the run folder."""
    logs = sorted(run.glob("scorer*.log"), key=lambda p: p.stat().st_mtime)
    if not logs:
        return {"passed": 0, "failed": 0, "running": False}
    log = logs[-1]

    def count():
        passed = failed = started = 0
        try:
            with open(log, "r", errors="replace") as f:
                for line in f:
                    if line.startswith("Test Case"):
                        if line.rstrip().endswith("started."):
                            started += 1
                        elif " passed (" in line:
                            passed += 1
                        elif " failed (" in line:
                            failed += 1
        except OSError:
            pass
        return {"passed": passed, "failed": failed, "running": started > passed + failed}

    return cached(("scorer", str(log), log.stat().st_mtime), 3600, count)


GENERIC = {"read": "Reading", "look": "Looking at the app", "write": "Writing a test", "test": "Running tests",
           "build": "Building the app", "wait": "Waiting for a run", "commit": "Committing", "shell": "Running a command",
           "delegate": "Briefing a helper"}
ROLE_MARKS = (("builder-prompt.md", "builder"), ("scorer-prompt.md", "scorer"), ("usability", "usab"), ("ux-", "ux"))


def classify(name, inp):
    """Turn one tool call into (kind, short text)."""
    base = os.path.basename(str(inp.get("file_path", "")))
    desc = str(inp.get("description") or "").strip()
    if name == "Read":
        if base.lower().endswith((".png", ".jpg", ".jpeg")):
            return "look", "Looking at a screenshot"
        return "read", "Reading " + base
    if name in ("Edit", "Write", "NotebookEdit"):
        return "write", "Editing " + base
    if name in ("Grep", "Glob"):
        return "read", "Searching the code"
    if name in ("Agent", "Task"):
        return "delegate", "Briefing a helper: " + (desc or "a task")
    if name == "Bash":
        cmd = str(inp.get("command", ""))
        if re.match(r"wait", desc, re.I) or re.search(r"\bsleep \d", cmd):
            kind = "wait"
        elif "xcodebuild" in cmd:
            kind = "test" if "test" in cmd else "build"
        elif "simctl" in cmd:
            kind = "look"
        elif "git commit" in cmd:
            kind = "commit"
        else:
            kind = "shell"
        return kind, desc or GENERIC[kind]
    return "shell", name


def transcript_brief(path):
    """First user message of an agent transcript (its brief), lower-cased; cached for good."""
    def read():
        try:
            with open(path, "r", errors="replace") as f:
                for _ in range(30):
                    line = f.readline()
                    if not line:
                        break
                    try:
                        d = json.loads(line)
                    except ValueError:
                        continue
                    if d.get("type") == "user":
                        c = (d.get("message") or {}).get("content")
                        return (c if isinstance(c, str) else json.dumps(c))[:4000].lower()
        except OSError:
            pass
        return ""
    return cached(("brief", str(path)), 10 ** 9, read)


def transcript_activity(path, private):
    """Tool calls of one agent transcript: the latest, a short log, and helpers still running."""
    def read():
        calls, agents, results, bg = [], {}, set(), [None]
        try:
            with open(path, "r", errors="replace") as f:
                for line in f:
                    is_use = '"tool_use"' in line
                    if not is_use and not (agents and '"tool_result"' in line):
                        continue
                    try:
                        d = json.loads(line)
                    except ValueError:
                        continue
                    content = (d.get("message") or {}).get("content")
                    if not isinstance(content, list):
                        continue
                    for b in content:
                        if not isinstance(b, dict):
                            continue
                        if b.get("type") == "tool_use" and d.get("timestamp"):
                            inp = b.get("input") or {}
                            kind, text = classify(b.get("name", ""), inp)
                            calls.append((d["timestamp"], kind, text))
                            if inp.get("run_in_background"):
                                bg[0] = text
                            if b.get("name") in ("Agent", "Task"):
                                agents[b.get("id")] = str(inp.get("description") or "helper")
                        elif b.get("type") == "tool_result":
                            results.add(b.get("tool_use_id"))
        except OSError:
            pass
        return calls, [t for i, t in agents.items() if i not in results], bg[0]

    calls, helpers, background = cached(("activity", str(path), os.path.getmtime(path)), 3600, read)
    if not calls:
        return None

    def hhmm(ts):
        try:
            return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%H:%M")
        except ValueError:
            return ""

    show = (lambda k, t: GENERIC.get(k, "Working")) if private else (lambda k, t: t[:90])
    _, kind, text = calls[-1]
    try:
        started = datetime.datetime.fromisoformat(calls[0][0].replace("Z", "+00:00")).timestamp()
    except ValueError:
        started = os.path.getmtime(path)
    since = int(time.time() - os.path.getmtime(path))
    if background and since > 90:  # quiet after starting a background run: it is waiting for that run
        kind, text = "wait", "Waiting for: " + background
    return {
        "kind": kind,
        "text": show(kind, text),
        "since": since,
        "running": int(time.time() - started),
        "calls": len(calls),
        "log": [{"t": hhmm(ts), "text": show(k, t)} for ts, k, t in calls[-8:]],
        "helpers": [] if private else [{"text": h[:60]} for h in helpers],
    }


def agent_activity(factory, run_name):
    """What the builder and the scorer of the current run are doing, from their Claude Code transcripts.
    The scorer's entries are reduced to generic words, so no scenario text leaves this process."""
    if not run_name:
        return {}
    mangled = re.sub(r"[^A-Za-z0-9]", "-", str(PROJECT["root"]))
    projects = Path.home() / ".claude" / "projects"
    newest = {}
    cutoff = time.time() - 24 * 3600
    for path in projects.glob(mangled + "*/*/subagents/agent-*.jsonl"):
        try:
            m = path.stat().st_mtime
        except OSError:
            continue
        if m < cutoff:
            continue
        brief = transcript_brief(path)
        if f"runs/{run_name}/".lower() not in brief:
            continue
        role = next((r for mark, r in ROLE_MARKS if mark in brief), None)
        if role and m > newest.get(role, (0, None))[0]:
            newest[role] = (m, path)
    out = {}
    for role, (_, path) in newest.items():
        act = transcript_activity(path, private=(role != "builder"))
        if act:
            out[role] = act
    return out


def snapshot(factory):
    global _last_good
    now = time.time()
    try:
        state = json.loads((factory / "state.json").read_text())
    except (OSError, ValueError):
        return _last_good  # missing or caught mid-write

    slice_ = state.get("slice", "?")
    attempt = state.get("attempt", 0)
    phase = str(state.get("phase", ""))
    runs = factory / "runs"
    run = runs / f"s{slice_}-a{attempt}"

    gate = gate_verdict(run / "gate.log")
    if phase in ("awaiting-user", "escalated"):
        stage = phase
    elif phase == "build":
        stage = {"run": "gate", "pass": "gate-pass", "fail": "gate-fail"}.get(gate, "build")
    elif phase == "score":
        stage = "score-done" if (run / "feedback.md").exists() else "score"
    else:
        stage = "idle"

    def review_active(word):
        newest = 0.0
        if runs.is_dir():
            for d in runs.iterdir():
                if d.is_dir() and word in d.name:
                    newest = max(newest, newest_mtime(d))
        return now - newest < REVIEW_ACTIVE_SECONDS

    reviewers = cached("reviewers", 5, lambda: {"ux": review_active("ux"), "usab": review_active("usability")})
    product = PROJECT["product"]
    builder_m = cached("builder", 5, lambda: newest_mtime(product, skip=("build", "inputs", "DerivedData")))
    run_m = newest_mtime(run, top_only=True)
    scorer_m = cached("scorer-tests", 5, lambda: newest_mtime(factory / "scorer" / "Tests"))
    try:
        state_m = (factory / "state.json").stat().st_mtime
    except OSError:
        state_m = 0.0

    history = state.get("history", [])
    delivered = len({str(h.get("slice")) for h in history if isinstance(h, dict)})

    _last_good = {
        "time": now,
        "slice": slice_,
        "attempt": attempt,
        "max_attempts": state.get("max_attempts_per_slice", 3),
        "phase": phase,
        "stage": stage,
        "run": run.name if run.is_dir() else None,
        "gate": gate,
        "scorer": scorer_counts(run) if run.is_dir() else {"passed": 0, "failed": 0, "running": False},
        "reviewers": reviewers,
        "delivered": delivered,
        "phase_for": int(now - state_m) if state_m else None,
        "builder_quiet": int(now - builder_m) if builder_m else None,
        "quiet": int(now - max(builder_m, run_m, scorer_m, state_m)),
        "agents": cached("agents", 2, lambda: agent_activity(factory, run.name if run.is_dir() else None)),
    }
    return _last_good


def make_handler(factory):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                body, kind = (HERE / "index.html").read_bytes(), "text/html; charset=utf-8"
            elif path == "/state":
                body, kind = json.dumps(snapshot(factory)).encode(), "application/json"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Serve the factory monitor on localhost.")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1", help="address to listen on; 0.0.0.0 lets other devices on your network open it")
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="the project root (holds factory.json); default: the current folder")
    args = ap.parse_args()
    root = args.root.resolve()
    try:
        cfg = json.loads((root / "factory.json").read_text())
    except (OSError, ValueError) as e:
        raise SystemExit(f"cannot read {root / 'factory.json'}: {e}")
    paths = cfg.get("paths", {})
    factory = root / paths.get("factory", "factory")
    PROJECT.update(root=root, product=root / paths.get("product", ""))
    if args.port == 8765 and isinstance(cfg.get("monitor"), dict) and cfg["monitor"].get("port"):
        args.port = int(cfg["monitor"]["port"])
    server = ThreadingHTTPServer((args.host, args.port), make_handler(factory))
    print(f"Factory monitor for {factory}\nOpen http://{args.host}:{args.port}  (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
