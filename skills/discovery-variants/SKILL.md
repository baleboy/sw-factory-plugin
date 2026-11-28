---
name: discovery-variants
description: "Run a round of design divergence from a discovery brief: parallel subagents each build a different rough clickable prototype, a fresh critic checks them, and the user picks and mixes. Use after discovery-brief, once per round."
---

# Discovery, phase 2: variants

People find out what they want by reacting to concrete options, not by describing it. Each round here produces several prototypes that disagree with each other, filters them through a critic, and records what the user kept. Invoking this skill is the user asking for subagents; launch them without asking again.

State lives in `discovery/<product-slug>/` (see `discovery-brief`). If `brief.md` is missing, run `discovery-brief` first.

## Round type

Read `decisions.md` to see where things stand.

- **Structure rounds** come first: greyscale wireframes that settle the flow, what is on each screen, and how the user moves between the main areas (tab bar, drawer, links on a home screen). Navigation is part of the structure; if no variant made it an explicit choice, ask about it before calling the structure settled. Repeat until the user says the structure is settled.
- **Skin rounds** follow: visual style explored on one representative screen with the structure frozen.

Keeping these apart is what makes the process fast. Polishing a screen whose structure then changes is wasted work.

## Steps

### 1. Pick stances

Choose three to five stances that would lead to visibly different products, derived from the brief. For a structure round these are bets about the product, for example: everything on one screen; a guided step-by-step flow; built around browsing history; built around a single daily suggestion. For a skin round they are moods drawn from the feel references. From round two on, most stances vary the direction the user chose, plus one wildcard. Tell the user the stances in one line each and proceed.

### 2. Launch the divergers in parallel

One subagent per stance, all launched in the same turn, in a response that contains only the Agent calls (a launch issued alongside other tool calls can be refused). Divergers and the merge carry the result and get a strong model; the critic measures and checks and can run on a cheaper one. Follow any cost preference the user has stated, and resume the same agent for a revision instead of starting a new one. Each gets `brief.md`, `research.md`, `decisions.md`, its stance, and an output folder `rounds/NN/<letter>/`. In a skin round each also gets the frozen structure prototype. Rules for each:

- Produce one self-contained `prototype.html`: no build step, no external dependencies, sized as a phone frame when the target is mobile.
- Make the core flow from the brief clickable end to end, with realistic made-up data.
- Structure round: greyscale, system font, text labels in place of icons, no branding.
- Skin round: keep the given structure exactly; change only type, color, spacing, shape and motion.
- Commit fully to the stance. Do not hedge toward a middle option.
- Write `notes.md`, five lines: the bet this variant makes and what it gives up.
- Do not read other variants.

### 3. Run the critic

One fresh subagent that has seen none of the above. It gets `brief.md` and the variant folders. For each variant it walks the core flow step by step, using a browser or screenshots if available and the code otherwise, and reports: where the flow breaks or takes extra steps; which must-haves are missing; which won't-haves crept in; one thing it does better than the others. It writes `rounds/NN/critique.md` with a short comparison table. It does not rank by taste; taste is the user's call.

If the critic finds a variant broken, have its diverger fix it once before showing the user.

### 4. Show and ask

Show the variants side by side in whatever way the surface allows: a published or previewed page that frames them together, or file paths to open in a browser. For each give one line with its bet and the critic's main flag. Then ask what to keep from each. Short reactions are enough ("flow from B, density of D, none of C").

### 5. Record

Append to `decisions.md`: round number and type, what was kept, what was rejected, and why, in the user's words. Record only what the user decided, not the agents' reasoning.

### 6. Next

- Structure not settled: run another structure round.
- Structure settled: have one subagent merge the kept parts into `rounds/NN/structure.html`, with its report listing every choice it made that the user did not. Confirm the merge by having the user click through the core flow from opening the app, and ask directly: is this how the app should open, and is this how you want to move between its parts? A structure picked from side-by-side wireframes is easy to accept and then reverse once the finished thing is in front of the user, and a reversal after the skin round costs far more. Put the merge's undecided choices to the user with a proposed answer each. Then run a skin round.
- Structure and skin settled: the next step is `discovery-handoff`.

Two or three rounds usually converge. If a fourth round is still wide open, the brief is probably the problem; go back and revise it with the user.
