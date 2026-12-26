# AI-Native Build Guide

A specification for building this project — an org-scoped, multiplayer, browser-automation
workflow builder — with a coding agent as the primary author.

This replaces `browser-automation-prompt-playbook.html` (26 chapters, ~90 prompts).
It is not a re-ordering of that book. It is built on a different premise.

## The premise

The old playbook told an agent **what to type next**. This one tells an agent
**what must be true when it is done**, and gets out of the way.

That change follows from how current models behave. Opus 5 and Sonnet 5 complete
multi-file features without leaving stubs, verify their own work unprompted, and
follow instructions literally enough that a micromanaged prompt now *costs* quality
rather than buying it. The bottleneck moved from "can the model do this step" to
"does the model know what correct looks like."

So the unit of work here is not a prompt. It is a **work order**: intent, the
invariants it must not break, what is out of scope, and a check that returns
pass or fail.

## Read in this order

| File | What it is |
|---|---|
| `03-start-here.md` | **Read first.** Taking this folder into an empty directory: what to copy, accounts to create, the kickoff prompt, and the per-unit loop |
| `00-brief.md` | The product, the domain model, and the eight invariants everything else references |
| `01-protocol.md` | How to run one unit. Session hygiene, effort routing, the standing instructions for `AGENTS.md` |
| `02-map.md` | The dependency graph, the three gates, and what can run in parallel |
| `10-track-ground.md` | G1–G4 — repo, tenancy, persistence, **the contracts** |
| `20-track-shell.md` | S1–S2 — dashboard shell, editor shell |
| `30-track-canvas.md` | C1–C3 — canvas, palette/inspector, multiplayer |
| `40-track-runtime.md` | R1–R4 — the run, live status, data passthrough, console |
| `50-track-nodes.md` | N1–N3 — the executors |
| `60-track-ops.md` | O1–O3 — billing, observability, deploy |
| `90-appendix-patterns.md` | The five prompt shapes worth reusing |
| `91-appendix-failures.md` | Failures this project actually hit, as up-front constraints |
| `92-appendix-v1-map.md` | Where each of the old 26 chapters went |

## Using it during a build

The guide is meant to be *read by the agent*, not just by you. Start a unit like this:

```
Read @guide/01-protocol.md and @guide/40-track-runtime.md, then execute unit R2.
Stop at the Done-when check and show me the evidence.
```

Everything the agent needs for that unit — intent, constraints, non-goals,
acceptance check, known failure modes — is in the unit. It should not need to ask
you what you meant, and it should not need the other 18 units in context.

## Regenerating the HTML views

Both HTML files live in this folder and are generated from the Markdown beside them:

```bash
python guide/build.py
```

| File | What it is |
|---|---|
| `guide/ai-native-build-guide.html` | Standalone page — open it in a browser. Four views, search, track filters, the dependency graph, light/dark, and progress tracking in localStorage |
| `guide/artifact.html` | The same content without the document skeleton, for publishing as an Artifact (the host supplies its own `<head>`/`<body>`) |

Markdown is the source of truth. Edit the Markdown, regenerate, never edit the HTML.
Nothing in either file loads from the network, so both work offline.
