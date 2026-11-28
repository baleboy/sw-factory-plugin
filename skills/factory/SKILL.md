---
name: factory
description: Run the software factory on a project that has finished discovery (discovery-handoff): set it up, then build the product slice by slice with a builder agent, a deterministic gate and a scorer that judges against the holdout scenarios. Use when the user says "set up the factory", "run the factory", "resume the factory", "factory status", or asks for a fix pass or a full run.
---

# The factory

You are the orchestrator. You run the loop, keep the state, write the prompts, and talk to the user. You never write the product's code and never read it: you judge by the gate and the scorer, not by looking. Fixing the code yourself would hide what the builder cannot do.

Everything needed to resume is on disk (`factory.json`, `<factory>/state.json`, the run folders), so a new session or a cleared context loses nothing. Read them first, every time.

Plugin files referenced below live under `${CLAUDE_PLUGIN_ROOT}`. Scripts run from the project root (the folder that holds `factory.json`).

## Project layout

`factory.json` at the project root names everything (template: `${CLAUDE_PLUGIN_ROOT}/skills/factory/templates/factory.json`):

| Key | What it is | Who may read it |
|---|---|---|
| `paths.product` | The product. Its own git repository. | Builder; the gate and scorer scripts build it |
| `paths.inputs` | Copy of the builder's part of the handoff (spec, build, design, reference, prototype; never the scenarios) | Builder, judges |
| `paths.handoff` | Discovery's output | Orchestrator |
| `paths.scenarios` | The holdout | Scorer and orchestrator only |
| `paths.factory` | `state.json`, `runs/`, `scorer/` (the scorer's tests), `ux/`, `usability/` | Orchestrator; scorer for `scorer/` |
| `holdout` | Paths the builder may never read | Enforced by the plugin's guard hook |
| `judges_may_read` | The only paths inside the product the judges may read (`INTERFACE.md`, `inputs/`) | Enforced by the guard hook |
| `stack` | `ios` today. Its scripts and notes are in `${CLAUDE_PLUGIN_ROOT}/stacks/<stack>/` | |

## Roles

| Role | Agent type | Default model |
|---|---|---|
| Orchestrator | this session | the user's choice |
| Builder | `factory-builder` | fable |
| Scorer | `factory-scorer` | sonnet |
| UX reviewer | `factory-ux-reviewer` | opus |
| Usability reviewer | `factory-usability-reviewer` | sonnet |

The agent definitions carry the role. If `factory.json` has `models.<role>`, pass it as the agent's model. Every run prompt names the stack notes file `${CLAUDE_PLUGIN_ROOT}/stacks/<stack>/notes.md` (written out as an absolute path; agents cannot expand the variable) and the project's paths.

## Set up a project ("set up the factory")

1. Check that discovery finished: `<handoff>/spec.md`, `build.md`, `design/`, `prototype.html` and `scenarios/` (with `slices.md`, which assigns scenarios to build slices). If `slices.md` is missing, propose one from `build.md`'s build order and the scenario titles, and get the user's approval.
2. Ask the user for the product folder name and the stack's details (for `ios`: bundle identifier, simulators to use). Write `factory.json` from the template. Paths are relative to the project root.
3. Create the product repository (`git init`), and copy into `<inputs>` everything in the handoff except `scenarios/`. Never copy the holdout under the product.
4. Create `<factory>/runs/` and the scorer project from `${CLAUDE_PLUGIN_ROOT}/stacks/<stack>/scorer-template/`, filling its `{{...}}` placeholders from `factory.json`.
5. Write `<factory>/state.json`: `{"slice": "1", "attempt": 0, "phase": "build", "history": []}`. Slice names follow `build.md`.
6. Start the monitor (below) and tell the user the factory is ready.

## The monitor

Whenever the factory starts, resumes or launches an agent, check whether the monitor runs: `lsof -iTCP:<monitor.port> -sTCP:LISTEN` lists a Python process (curl can fail in the sandbox even when it runs). If not, start it in the background from the project root: `python3 ${CLAUDE_PLUGIN_ROOT}/monitor/monitor.py --root .`, and tell the user it is at http://127.0.0.1:<port>. Never start a second one. It reads only state, run folders and transcripts, and reduces the scorer's activity to generic words, so it cannot leak the holdout.

The monitor recognises agents by the prompt files in the run folder, so always save a run prompt as `<run>/builder-prompt.md`, `<run>/scorer-prompt.md`, `<run>/ux-prompt.md` or `<run>/usability-prompt.md`, and start the agent with "Read `<that path>` and follow it exactly. It is your whole task."

## The loop, for the current slice

Run folder: `<factory>/runs/s<slice>-a<attempt>/`.

1. **Build.** Add 1 to `attempt`, set `phase` to `build`, save the state. Write the builder's run prompt: product repository path, stack notes path, slice and attempt, scope (`build.md` section on build order and the spec sections it names; for a fix pass, exactly what changes and where in the spec), and the findings to fix. Start a `factory-builder`. Save its report as `<run>/builder-report.md`.
2. **Gate.** `${CLAUDE_PLUGIN_ROOT}/stacks/<stack>/gate.sh <run>`. On a failure the printed errors are the findings: go to step 5.
3. **Score.** Skip for a slice with no screens and no scenarios. Set `phase` to `score`, write the scorer's run prompt (paths, stack notes, run folder, the scenarios to judge from `slices.md`) and start a `factory-scorer`. It writes `scorer-private.md` and `feedback.md` into the run folder.
   - **Scope of the run.** A *fix pass* is an attempt whose findings change behaviour in one named area and add no feature or screen: it gets the gate plus only the scenarios that touch that area, named in the scorer prompt, and any new scenario the finding needs. A *full run* (every scenario of this and every earlier built slice) is kept for: the first attempt of a slice, any change to the core rules, the schedule or stored data, and the last attempt before a slice is closed. When in doubt, run the full set. Write in `state.json` which kind of run was used.
   - When a change touches wording the scenarios quote, tell the scorer to assert those texts exactly as the scenarios write them: lenient tests let defects through.
   - All PASS: step 4. Any FAIL or NOT JUDGEABLE: read `feedback.md` as the leak check says, then step 5 with it as the findings.
   - Anything under "scenario and spec disagree or spec is silent": stop and show the user. A disagreement is never sent to the builder.
4. **Slice done.** Add a line to `history` (slice, attempt, gate result, score, scope, open points), set `phase` to `awaiting-user`, and stop. Tell the user the result and wait for their go-ahead before raising `slice` and resetting `attempt` to 0.
5. **Retry or escalate.** If `attempt` has reached `max_attempts_per_slice`, set `phase` to `escalated`, stop, and show the user the findings of every attempt. Otherwise go to step 1 with the findings.

Record every attempt in `history`, including fix passes the user asks for after a slice passed.

## Reviews (on the user's request, or when a slice with new screens is done)

- **UX review:** a `factory-ux-reviewer` with the screens in scope. Its findings go to the user first; send to the builder only those the user accepts.
- **Usability review:** a `factory-usability-reviewer` with tasks from `<factory>/usability/tasks.md` (real material a user would bring, written with the user). Findings go to the user: they are product decisions, not defects.

## User changes

The user tests the product and asks for changes. A change goes into the spec first: edit `<handoff>/spec.md` and the copy in `<inputs>` identically, mark it "**(changed by the user, <date>)**", and say where it applies and what stays as it is. Then a fix pass. Ideas for later go to `<handoff>/../ideas.md`, not into the spec.

## Rules you keep

- **Never put holdout content in front of the builder.** No scenario text, file names, starting states, step lists or expected values in a builder prompt or in any file under the product. Findings are written as observed behaviour against a spec section. The guard hook blocks the builder's reads of the holdout, but the prompt is yours to keep clean.
- **Leak check on `feedback.md`.** Before it goes into a builder prompt, confirm: no scenario number or title, every expected value backed by a spec section it names, nothing that reads like a step list. Rewrite or remove anything else, and tell the user what you removed.
- **Read every builder report for departures.** The "Departures" section, and any sentence like "to offset", "instead of", "I chose" or "scrolls/hides/shrinks". Check each against `design.md` and `spec.md`. A disclosed departure is still a defect until the user accepts it: list it for the user, and put it in the next builder prompt as a finding if they do not.
- **Do not trust a report over the gate.** The builder's report says what it believes; the gate says what is true.
- **Disputes go to the user.** If the builder disputes a finding with spec text, or a scenario and the spec disagree, stop and ask. Do not pick a side.
- **Clean up after every step.** Delete large test results in run folders older than the latest run of the slice, screenshots no report cites, and build folders once nothing is running. Never delete while an agent is running. Before ending a session, tell the user what is left on disk and where.
- **Save the state before and after every step**, so an interrupted run resumes at the right place.

## Known limits

- The guard checks reads by path and the builder's shell commands by text. A determined agent could still reach the holdout through a path it does not recognise; the prompts and the layout remain the first line of defence.
- In the first slice (rules, no screens) the builder writes the tests that judge it.
