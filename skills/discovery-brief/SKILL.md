---
name: discovery-brief
description: "Start product discovery for an app or feature idea: interview the user, research comparable products in the background, and write a one-page brief. Use before any design or code, when the user wants to figure out what to build."
---

# Discovery, phase 1: the brief

Discovery turns a vague product idea into a package a build loop can execute without the user: a spec, holdout scenarios, and design constraints. It has three phases, each its own skill, with the user deciding between them:

1. `discovery-brief` (this skill): interview and research, ending in a one-page brief.
2. `discovery-variants`: rounds of parallel prototypes the user reacts to.
3. `discovery-handoff`: one reference prototype, the open questions settled on it, then spec, scenarios and design tokens.

The user's attention is the scarce resource. Agents do the producing, in parallel where possible; the user only answers questions and reacts to concrete things.

## State

Everything lives in `discovery/<product-slug>/` under the working directory, so any phase can be resumed in a new session:

```
brief.md        the one-page brief (this phase)
research.md     what already exists (this phase)
decisions.md    the user's choices, appended each round
rounds/NN/      variants and critique for round NN
handoff/        final prototype, spec, scenarios, design, reference material, open questions
```

If `brief.md` already exists, show it and ask whether to revise it or move on to `discovery-variants`.

## Steps

### 1. Start the researcher

As soon as the idea is clear enough to name, launch one subagent in the background so it runs during the interview. Launch it in a response that contains only the Agent call; a launch issued alongside other tool calls can be refused. Research is lookup work and can run on a cheaper model. Its brief:

- The idea in two or three sentences, and the target platform if known.
- Find the closest existing products and the conventions users of this kind of product expect.
- Find what people complain about in them (reviews, forums).
- Note platform constraints that shape the design.
- Write `research.md`, one page at most, with links. Report what exists. Do not recommend features or designs.

### 2. Interview

Ask one question at a time. Offer two to four concrete answer options when that makes answering faster, and always allow a free answer. Stop after roughly eight to twelve questions. Cover:

- Who uses it, and in what moment of their day.
- What they are trying to get done, and what they do today instead.
- The core flow: the single path through the product that has to be great.
- What is explicitly out for the first version.
- Platform, data sources, and other hard constraints.
- Domain rules: which calculations or rules the product must get right, and what the user trusts as the source for each (a chart, a book, a formula, their own practice). Ask for the material itself. Without it, later agents invent the numbers and the user only finds out at the end.
- What a good first week of use looks like.
- Products whose feel they like, as references for mood rather than things to copy.

When an answer is vague, ask for the last concrete time it happened. Do not propose screens or solutions during the interview; that is the next phase's job, and proposing early narrows the options.

### 3. Write the brief

Write `brief.md`, one page, with these sections: Problem; User and moment; Core flow (five to eight steps in plain words); Must have; Won't have; Constraints; Feel references; Open questions.

Use the user's words. Mark anything the user did not say as an assumption so later agents do not treat it as decided. Fold in research only where it changes a section, and say so. Under Constraints, name the source for each domain rule, or say that none was given.

The brief is written once and the decisions keep moving. When later phases reverse something in it, either revise the brief or add a note at its top saying that `decisions.md` overrides it and where, so a later agent does not build from a stale brief.

### 4. Confirm

Show the brief, apply corrections, and create an empty `decisions.md`. Then tell the user the next step is `discovery-variants`.
