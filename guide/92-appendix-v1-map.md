# Appendix C · Where the old 26 chapters went

A reading aid, not a migration path. If you know the original playbook, this says where
each chapter's content lives now — and, where the answer is "nowhere", why.

## Chapter → unit

| # | Old chapter | Now | Note |
|---|---|---|---|
| 1 | Project Setup | **G1** | Merged with ch2 |
| 2 | Agentic Coding Setup | **G1** | The `CLAUDE.md` symlink and sonner, plus the standing instructions the original never had |
| 3 | Auth Setup | **G2** | Merged with ch4 |
| 4 | Organization Setup | **G2** | The clean-up steps disappear — G1 states the layout convention, so there is nothing to clean up |
| 5 | Dashboard Layout | **S1** | Nine steps become one unit. The workflow-nav move (built in `components/`, relocated to `features/`) is designed out |
| 6 | Database setup | **G3** + **S1** | Schema and data functions in G3; the actions and sidebar wiring move to S1, where their caller is |
| 7 | Workflow Page | **S2** | |
| 8 | Trigger.dev Setup | **R1** | No longer a standalone chapter — it is setup *for* the run, so it lands with it |
| 9 | Canvas Setup | **C1** | Including the hydration fix, now a constraint rather than a later repair |
| 10 | Custom Nodes | **G4** ★ | **The biggest move.** The registry and step-node arrived here as copy-pasted files. They are now the keystone unit, written first, with the types derived rather than pasted |
| 11 | Live Blocks Setup | **C3** | |
| 12 | Liveblocks Auth | **C3** | Merged — the original split the auth endpoint from the room scoping, and shipped a gap between them |
| 13 | Names and Avatars | **C3** | |
| 14 | Workflow Toolbar | **C2** | Nine prompts become one unit. The right-sidebar template file is designed rather than pasted |
| 15 | Workflow Execution | **R1** | |
| 16 | Browserbase & Stagehand | **R1** + **N1** | Setup with the run; the executor pattern with the first node |
| 17 | Data passthrough | **R3** | Kept almost intact — these prompts were already well shaped |
| 18 | Live Run Status | **R2** | Kept almost intact |
| 19 | Remaining Nodes | **N2** | The convention it documents moves to **G4**, five units earlier. That is what makes N2 four sentences |
| 20 | Email Node — Resend | **N3** | The original chapter was a single unpublished prompt ("Add Email Node"). Now it carries the invariant it proves |
| 21 | Console panel for logs | **R4** | Its three retroactive "fixes" become constraints and watch-for entries |
| 22 | Session Replay | **R4** | Merged — replay is a column in the console, not a separate build |
| 23 | Billing | **O1** | Kept structurally; the `premium` flag now lives on the registry entry from N2 rather than being introduced here |
| 24 | Sentry Setup | **O2** | |
| 25 | Polish | **S1** + **R4** | Dissolved. The empty-state button is wired in S1 where it is created; Run/Stop belongs with the console that knows what is live |
| 26 | Final Deployment | **O3** | Now carries the env matrix and the two-artifact warning |

## What was removed, and why

**The retroactive "Fixes" sections.** Chapter 21 ended with three fixes found on camera
after running its own prompts. Chapters 8.5, 11.9, 15.1, 17.2, 17.3 in the commit history
are the same thing. All of them are now **Watch for** entries in the unit that would
introduce them. A known failure mode stated before the work is a constraint; stated after,
it is rework.

**Micromanaged file layout.** *"Pull the whole thing into a new component called
`workflowNav`, defined in the same file"* — followed a step later by moving it. The folder
convention is stated once in G1 and obeyed from the first file.

**Defensive prompt scaffolding.** *"Don't build custom components or write custom css to
match the design; just use the default popover and sidebar components that already
exist."* Reduced to a single constraint line. That phrasing was written for a model that
needed to be talked out of over-building; on current models it is largely unnecessary and
the surviving version says it once.

**"Copy this file from the GitHub repo."** Three chapters injected pre-written files
(`node-registry.tsx`, `step-node.tsx`, `right-sidebar.tsx`). Those are now specified —
G4 and C2 describe what the file must guarantee, and the agent writes it. The pasted
version taught nothing and could not be adapted.

## What was kept, deliberately

**The chapter-19 pattern**, promoted from a late discovery to the organizing principle of
the whole guide. Document the convention, then each instance is a sentence.

**The chapter 17, 18, 21 and 22 prompt style.** Those were already intent-shaped —
describing an outcome and the reason behind a constraint rather than a sequence of edits.
Several of their sentences survive nearly verbatim in R2, R3 and R4, because they were
right.

**Progressive risk ordering.** Placeholder canvas → real canvas → collaborative canvas.
The original had the right instinct; this guide just moves the payoff earlier.

## The arithmetic

| | Old | New |
|---|---|---|
| Units of work | 26 chapters / ~90 prompts | 19 units |
| Units that are pure setup | ~12 of 26 (46%) | 6 of 19 (32%), and they carry invariants |
| Prompts with an acceptance check | 0 | 19 |
| Position of first real execution | ch 15 of 26 (58%) | Gate B at unit 9 of 19 (47%) |
| Position of the node convention | ch 19 of 26 (73%) | **G4, unit 4 of 19 (21%)** |
| Retroactive fix sections | 6 | 0 — moved to *Watch for* |
| Parallelizable lanes | 0 | 3, after G4 |
