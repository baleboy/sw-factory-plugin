# sw-factory

A Claude Code plugin for building an app with agents, in two phases:

1. **Discovery** turns an idea into a build package. `discovery-brief` interviews you and researches comparable products. `discovery-variants` has parallel agents build rough clickable prototypes, and a critic reviews them. `discovery-handoff` merges your picks into one reference prototype and extracts the package: `spec.md`, `build.md`, the design tokens, and **holdout scenarios** that the builder never sees.
2. **The factory** builds the product slice by slice. A **builder** agent writes the code. A **gate** (a build plus unit tests, with no model involved) checks it. A **scorer** agent drives the running app and judges it against the holdout. The orchestrator, your session running the `factory` skill, keeps the loop, the state and the rules, and never touches the code.

## What's in the plugin

| Path | What |
|---|---|
| `skills/discovery-*` | The three discovery skills |
| `skills/factory/` | The orchestrator's runbook, and the `factory.json` template |
| `agents/` | Builder, scorer, UX reviewer and usability reviewer, each with a pinned model |
| `hooks/guard.py` | Blocks the builder from reading the holdout, and the judges from reading the product's code |
| `stacks/ios/` | The gate and scorer scripts, the scorer's project template, and the stack notes (commands, devices, known problems) |
| `monitor/` | A live view of the factory, at http://127.0.0.1:8765, with Amiga, ZX Spectrum, C64 and Classic Mac skins |

## Use

```
claude --plugin-dir /path/to/sw-factory-plugin
```

Then, in a project folder:
- **"start discovery for an app that…"** runs the discovery skills, in order.
- **"set up the factory"** writes `factory.json`, the product repository, the scorer project and the state.
- **"run the factory"** / **"resume the factory"** / **"factory status"** run and report on the loop.

## Requirements (iOS stack)

Xcode with the simulators named in `factory.json`, `xcodegen`, and `python3`.

## Adding a stack

Copy `stacks/ios/` to `stacks/<name>/`, then rewrite:
- `gate.sh`: build and unit tests, printing `GATE PASS` or `GATE FAIL`
- `run-scorer.sh`: install a fresh build and run the scorer's tests
- `scorer-template/`
- `notes.md`

Add a `<name>` section to `factory.json`. The agents and the runbook refer only to the stack notes, so they don't change.
