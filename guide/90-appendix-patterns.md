# Appendix A · Five prompt shapes worth reusing

These are the shapes that hold up. Each is stated as a rule, then shown with a before and
after taken from this project.

---

## 1 · Convention, then instances

Write the recipe into `AGENTS.md` **before** the things that follow it. Every instance
afterwards is one sentence.

This is the highest-leverage pattern in the whole guide, and in the original build it was
discovered at chapter 19 of 26 — after five nodes had already been written by hand.

> **Before** (per node, ×5)
> "Inside `features/workflows/nodes/act.ts` create an async function that takes the
> context and values, calls `stagehand.act(...)`, returns `{ success, message, url }`.
> Then export it from `node-executor.ts` and add an entry to `node-registry.ts` with
> kind action, label Act, icon Pointer, accent violet, a multiline instruction field, and
> outputs success, message, url."

> **After** — once `AGENTS.md` documents the three edits:
> "Add an `act` node — a Stagehand-powered action node with a single multi-line
> instruction field. It performs an action on the page using Stagehand's act method.
> Surface whether it worked, a short message, and the resulting URL as outputs.
> Follow our convention for adding a node."

The second is shorter *and* better: it says what the node is for, and lets the codebase
answer where things go.

---

## 2 · The symptom, not the fix

When something is wrong, describe what you observe and why it matters. Do not prescribe
the change — the model finds a better one than you would have specified, and prescribing
locks it out.

> **Weak** — "Add `metadata.flush()` after setting status to running in run-workflow.ts"

> **Strong** — "Right after marking a node running, force the metadata to flush —
> otherwise that state gets overwritten by *done* before it's ever pushed and we'd never
> see the spinner."

The second survives a refactor of how metadata is published. The first does not.

---

## 3 · Constraint over instruction

State what must be true, not what to type. Constraints compose; instructions conflict.

> **Instruction** — "Pull the workflow list into a new component called `WorkflowNav`
> defined in the same file, then move it to `features/workflows/components/workflow-nav`
> and adjust the `use client` directive."

> **Constraint** — "The workflow list is a client component in the feature folder. One
> component owns both the expanded and collapsed states."

The instruction version encodes a refactor the original build actually performed —
building it in one place and moving it a step later. The constraint version never creates
the file in the wrong place to begin with.

---

## 4 · Prove the impossible

The strongest acceptance criterion is not a passing test. It is a demonstration that the
wrong thing *cannot compile*.

> **G4's Done-when** — "Temporarily add an action entry to the registry with no executor.
> `npm run typecheck` must now fail, naming `nodeExecutors` and the missing key. Remove it
> and confirm it passes. Paste both outputs."

A test can be deleted, skipped, or left stale. A type-level guarantee is checked on every
build by something that has no opinion about whether you meant it.

Where a unit's real risk is "someone will later add X and forget Y", spend the effort on
making that combination unrepresentable, and make the *proof* the acceptance check.

---

## 5 · Non-goals are part of the spec

Current models complete more than they are asked to. The fix is not a sterner tone — it is
naming the boundary.

Every unit in this guide has a **Non-goals** field, and several of them exist because of a
specific temptation:

| Unit | Non-goal | The temptation it blocks |
|---|---|---|
| R1 | "Any executor" | Writing `open-url` while you are in the file anyway |
| R2 | "Durations, outputs, errors" | Extending `RunStep` before the console needs it |
| C1 | "Adding nodes, editing values" | Building the palette because the canvas looks empty |
| G4 | "Anything that reads the database" | Wiring the validator to a real workflow to try it |

A non-goal is cheaper than a correction. It also tells the agent that the omission is
deliberate, so it does not helpfully fill the gap.

---

## The anti-patterns, once more

Do not write these. They were correct advice for an older generation of model and are now
actively harmful:

- "Include a final verification step" / "double-check your answer"
- "Use a subagent to verify"
- "After every N tool calls, summarize progress"
- "CRITICAL: you MUST…" / "If in doubt, use…"
- "Explain your reasoning in your response"
- "Be thorough" / "Go above and beyond"

If output quality is the problem, raise `effort`. If scope is the problem, add a non-goal.
If correctness is the problem, add a Done-when that a command can answer. None of those
three is a tone problem.
