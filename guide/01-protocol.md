# 01 · Protocol

How to run one unit. This page is the operating manual; the tracks are the work.

## The anatomy of a unit

Every unit in this guide has the same eight fields. Nothing else.

| Field | What it is for |
|---|---|
| **Needs** | Unit ids that must be done first. Anything not listed is not a dependency — the unit is safe to run in parallel with it |
| **Mode** | `plan` (explore and produce a plan before editing) or `direct` (start editing) |
| **Effort** | The `effort` level, and by extension how much the agent will explore before committing |
| **Skills** | Agent skills to load before starting. Loading the right skill replaces explaining the vendor's API |
| **Intent** | What must be true afterwards, in prose. This is the copyable part |
| **Constraints** | Bounded list of must / must-not, usually referencing an invariant |
| **Non-goals** | What is explicitly out of scope. Prevents the scope drift current models are prone to |
| **Done when** | A command, or an observation a human makes in under a minute. Pass or fail, no judgement call |
| **Watch for** | Failure modes this project actually hit. Stated up front instead of fixed afterwards |

## Running a unit

```
Read @guide/01-protocol.md and @guide/<track file>, then execute unit <id>.
Follow the constraints exactly. Stop at Done-when and show me the evidence.
```

That is the whole invocation. Do not paste the unit body — the agent reads it. Do not
add "be thorough" or "double-check your work"; see *What not to say* below.

**One unit per session.** `/clear` between units. The exceptions are marked: a few units
in a track share enough context that running them back to back is cheaper than
re-establishing it.

**Plan mode where the unit says `plan`.** Those are the units where the approach is
genuinely uncertain, or where the change spans files the agent has not read. For
`direct` units the diff is describable in a sentence and planning is pure overhead.

## Effort routing

`effort` defaults to `high` on the API and in Claude Code. This guide sets it per unit,
because the right level is not uniform and carrying one setting across the whole build
wastes tokens on the easy units and under-thinks the hard ones.

| Level | Used here for |
|---|---|
| `low` | Nothing in this build. Reserve it for subagents doing bounded lookups |
| `medium` | Vendor wiring where a skill already knows the answer — G2, O2, O3 |
| `high` | Most units. The default |
| `xhigh` | The four units where a wrong architecture is expensive to undo: **G4, C3, R1, R2** |
| `max` | Not used. On this codebase it buys overthinking, not correctness |

Hold effort constant *within* a session — changing it invalidates the prompt cache.

## What not to say

Current models verify their own work, scope to what was asked, and narrate progress by
default. Instructions written to force those behaviours now cause the opposite. Do not
add any of these to a unit, to `AGENTS.md`, or to an ad-hoc prompt:

| Do not write | Because |
|---|---|
| "Include a final verification step" / "double-check your answer" | Causes over-verification. Removing it costs no quality |
| "Use a subagent to verify" | Same, and it multiplies cost. Verification belongs in the main loop |
| "After every N tool calls, summarize progress" | Narration is already the default; scaffolding makes it worse |
| "CRITICAL: you MUST use tool X" / "if in doubt, use X" | Written to fight an older model's reluctance. Now overtriggers |
| "Delegate to subagents where possible" | This model already over-delegates. See the standing instructions below |
| "Explain your reasoning in the response" | Wasted tokens, and on some models it trips a refusal category |

The reverse is also true: if a unit's output is wrong, the fix is usually a **constraint
you failed to state**, not a sterner tone.

## Standing instructions

These belong in `AGENTS.md`, written in **G1**, before any feature work. They are the
behaviours this codebase wants from every agent that touches it, and they are the reason
the units below can be as short as they are.

```md
# Working in this repo

## Scope
Deliver what was asked, at the scope intended. Make routine judgment calls yourself,
and check in only when different readings of the request would lead to materially
different work. If the request seems mistaken or a better approach exists, say so in a
sentence and continue with the task as asked rather than quietly narrowing, widening,
or transforming it. Finish the whole task, and stop short of actions clearly beyond it.

## Simplicity
Don't add features, refactor, or introduce abstractions beyond what the task requires.
A bug fix doesn't need surrounding cleanup. Don't design for hypothetical future
requirements. Don't add error handling, fallbacks, or validation for scenarios that
cannot happen — trust internal code and framework guarantees, and validate only at
system boundaries (user input, external APIs). Don't add docstrings, comments, or type
annotations to code you did not change.

## Grounding
Never speculate about code you have not opened. If a file is referenced, read it before
answering. Before reporting progress, audit each claim against a tool result from this
session — if something is not verified, say so. If tests fail, say so with the output.

## Delegation
Delegate to a subagent only for large, genuinely independent, parallelizable work such
as a wide multi-file investigation. Do not delegate work you can finish in a handful of
tool calls, and do not use subagents to verify your own work. Keep spawn counts low.

## Libraries over training data
This Next.js version has breaking changes from your training data — read the relevant
guide in `node_modules/next/dist/docs/` before writing App Router code.
For React Flow, consult reactflow.dev/llms.txt rather than recalling the API.
For anything with an installed agent skill (Clerk, Liveblocks, Trigger.dev, Neon,
Resend), load the skill instead of reasoning from memory.

## Communication
Lead with the outcome: the first sentence after finishing answers "what happened."
Supporting detail after. Keep responses concise; spend most of the response on the
main answer, not on caveats.
```

## Where knowledge goes

Three places, and putting something in the wrong one is the most common way this build
degrades.

| Put it in | When | Loaded |
|---|---|---|
| `AGENTS.md` | It applies to nearly every session — repo conventions, the node-adding recipe, library rules | Every session. Keep it short; a bloated file gets ignored wholesale |
| A skill (`.claude/skills/`) | It is a vendor's API, or a workflow that only matters sometimes | On demand |
| This guide | It is about *this build's sequence* — what to build next and what done means | When you point at it |

For each line you are about to add to `AGENTS.md`, ask: *would removing this cause the
agent to make a mistake?* If not, cut it.

## Verification, in order of preference

1. **A command.** `npm run typecheck`, `npm run lint`, `npm run build`. Cheapest, and the
   agent can close the loop itself.
2. **A type-level proof.** Several units here assert something is *impossible* — e.g. G4
   requires demonstrating that registering an action without an executor fails `tsc`.
   Stronger than a test, because it cannot rot.
3. **A scripted observation.** A two-node graph that must paint green in order.
4. **A human look.** Only where the thing being checked is visual. Ask for a screenshot,
   not an assurance.

Never accept "I verified it works" as evidence. Ask for the output.

## When a unit stalls

If you have corrected the agent twice on the same point, the session's context is now
mostly failed approaches. `/clear`, and restart the unit with the correction folded in
as a **constraint**. A clean session with a better-specified unit beats a long session
with accumulated corrections, every time.

If the unit itself turns out to be under-specified, fix the unit file before re-running
it. The guide is a working document, not a record of the original plan.
