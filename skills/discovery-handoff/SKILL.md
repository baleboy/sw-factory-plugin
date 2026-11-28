---
name: discovery-handoff
description: "Finish product discovery: merge the chosen variants into one reference prototype and extract the spec, holdout scenarios and design tokens a build loop or software factory needs. Use once structure and style are settled in discovery-variants."
---

# Discovery, phase 3: handoff

This phase turns the user's choices into the package a non-interactive build loop needs: something to build from, and something separate to be judged against. State lives in `discovery/<product-slug>/` (see `discovery-brief`). If `decisions.md` does not show both structure and skin as settled, run `discovery-variants` first. Invoking this skill is the user asking for subagents.

## Output

```
handoff/
  prototype.html     the reference prototype
  spec.md            what the product does
  design/            tokens.json and design.md
  scenarios/         holdout scenarios, one file each, plus README.md and the consistency report
  reference/         source material the rules depend on (charts, tables, book pages the user supplied)
  open-questions.md  for the user, not the builder
```

## Running subagents

- Launch subagents in a response that contains only the Agent calls. A launch issued alongside other tool calls can be refused.
- Match the model to the step. The reference prototype and the spec carry the result and get the strongest model the user is willing to pay for; scenarios, design extraction and the consistency check are careful but mechanical and can run on a cheaper one. Follow any cost preference the user has stated.
- For a revision, resume the agent that wrote the thing instead of starting a fresh one; it already holds the context.
- Batch the user's answers and run one update pass over spec and scenarios, not one pass per answer.

## Steps

### 1. Reference prototype

One subagent builds `handoff/prototype.html` from `brief.md`, `decisions.md` and the kept variants. It covers the core flow plus first-run, empty and error states, which earlier rounds usually skipped. Its report must list every choice it made that the user never did, every place the prototype departs from the brief, and every number or rule it invented (formulas, timings, defaults, sample content).

Show the prototype to the user. Make small corrections directly rather than starting another round.

### 2. Settle the open questions before extracting

Everything below is derived from the prototype, so a decision that changes later means redoing the spec, the scenarios and the design. Ask now.

Write `handoff/open-questions.md` from the prototype agent's list. For each question say what the prototype does today and give a proposed answer, so that "ok" settles it. Group them, and mark the ones that would change the product most. Ask the user to answer in the file or in conversation; either works. Explain any question the user does not understand, and research any they hand back.

Record the answers in `decisions.md` in the user's words. Where the user did not answer and a proposal stands, record it as the agent's proposal, not as a decision.

Then bring the prototype in line with the answers that change the structure or the core flow, and show it again. Do not continue until the user approves the prototype with the questions answered.

### 3. Extract, in parallel

Three subagents, each given the approved prototype, `brief.md` and `decisions.md`:

- **Spec** writes `spec.md`: screens and their states, the data the product keeps, the rules it follows, and what is out of scope. It describes behavior, not implementation, and takes platform and stack constraints only from the brief. It notes where the prototype fakes something the real product must do, and gives each rule with numbers and a worked example. It marks every agent proposal as an assumption and lists them in one place. It must not mention the scenarios.
- **Scenarios** writes ten to twenty-five files in `scenarios/`, each an end-to-end user story found by walking the prototype: starting state, what the user does, what they should observe, all in plain language with concrete data. Outcomes must be observable from outside the product. Include unhappy paths and returning-user cases. It checks computed numbers by hand against the rule and does not copy canned numbers from the prototype. It must not read the spec. It also writes `scenarios/README.md` stating that these are a holdout set: the agents that build the product must never read this folder; only the scorer does.
- **Design** writes `design/tokens.json` (colors, type scale, spacing, radii) and `design/design.md` (component inventory and usage rules, with the prototype as visual reference).

### 4. Consistency check

One fresh subagent reads `spec.md` alone, then each scenario, and answers: can the expected outcome be worked out from the spec? It recomputes the numbers. It fixes mechanical mismatches itself in the same pass, in whichever file is plainly wrong (an arithmetic slip, a wrong label, a missing navigation step in a scenario; a label or small rule the spec plainly intends but does not state), never mentioning the scenarios in the spec or the spec in a scenario. It does not settle product decisions. It writes its report to `scenarios/consistency-check.md`, inside the holdout folder because it quotes the scenarios: what it fixed, the product decisions needed, the scenario expectations that rest on unconfirmed proposals, and the spec statements no scenario exercises.

Product decisions go to the user, each with a proposed answer. Whatever stays undecided goes in `open-questions.md`.

### 5. When a decision changes after approval

It will happen: the user reads the spec and changes their mind.

- Record the change in `decisions.md` in the user's words, including which earlier decision it reverses.
- A change to the structure or the opening of the app goes through the prototype first. Revise it, show it, get approval, then update the spec and the scenarios.
- A smaller change can be spec-only. The spec then keeps a section "Where this spec overrides the prototype", a table of each point where the prototype shows something else, and states that the spec wins. Add the new parts to `design/design.md` as built from existing components.
- The scenario writer cannot walk a feature the prototype does not show and must not read the spec. Give it a sheet with the decisions, the exact labels the spec introduced and the changed rules with worked numbers, and nothing else from the spec.
- Run the consistency check again after any pass that touched the spec or the scenarios.
- Rewrite `open-questions.md` so it lists only what is still open. The answered ones live in `decisions.md`.
- If `brief.md` now contradicts the decisions, add a note at its top saying that `decisions.md` overrides it and where.

### 6. Close

Tell the user what is in `handoff/`, list the open questions, and say which behaviours in the spec are the agent's proposals and which features the user has only seen described, not as screens. State how it feeds a build: the builder gets `spec.md`, `design/`, `reference/` and the prototype as visual reference; the scorer gets `scenarios/` and the running product; the two never share context. `open-questions.md` stays with the user.
