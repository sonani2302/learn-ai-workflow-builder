# Track: Nodes — N1 · N2 · N3

This track is the payoff for G4. N1 establishes the pattern against a real executor; N2
is four near-identical entries; N3 exists to prove the contract does not assume a browser.

**If N2 is not close to mechanical, something in G4 was under-specified.** Fix G4's
output before writing four executors around the gap.

---

## N1 · open-url — the reference node

**Needs** — R1 · **Mode** `direct` · **Effort** `high`
**Skills** — none (Stagehand usage is in `AGENTS.md`)

### Intent
The first real executor. A node that takes a URL, navigates the run's browser to it, and
reports back where it landed and what the page is called.

### Constraints
- Three edits and no others — the convention `AGENTS.md` already states:
  1. `features/workflows/nodes/open-url.ts` — the executor.
  2. `node-executor.ts` — one line in the map.
  3. `node-registry.ts` — the manifest entry: kind `action`, label, icon, accent, one
     `url` field with a placeholder, and outputs `url` and `title`.
- **I6** — return a `JsonObject`. Not the page, not the Stagehand response.
- **I7** — get the session from `context.browser()`. Do not construct one.
- Fail loudly where it cannot go. An empty or malformed URL is a `NodeInputError` — the
  field is wrong and a retry finds the same field. A navigation that fails for any other
  reason is an ordinary error and stays retryable.
- Add the Stagehand usage guide to `AGENTS.md` before starting: the class import, `init`,
  `context.activePage()`, and the `act` / `extract` / `observe` / `agent` signatures.
  N2 depends on it and should not have to rediscover it.

### Non-goals
Any other node. Screenshots. Waiting strategies beyond what Stagehand does.

### Done when
`npm run typecheck` clean. Run `start → open-url` against a real URL: the run's log shows
the returned `{ url, title }`, and the console (if R4 is done) shows it as the step's
output. Run it with the field empty: the step fails with a message naming the field, and
does **not** retry.

### Watch for
- Touching `run-workflow.ts` or `step-node.tsx`. If either needs editing to make this node
  work, **I1** is broken and the fix belongs in G4, not here.
- **Stagehand's logger throws inside the Trigger.dev bundle.** Stagehand logs through pino,
  which reaches its worker thread by resolving a file path at run time. The Trigger build
  bundles the package into one chunk, that path stops existing, and the constructor throws
  before a session is ever opened — so the failure leaves nothing on Browserbase to look
  at, which makes it hard to diagnose from the symptom. Construct it with
  `disablePino: true` and pass a `logger` that writes to the run's log instead.

---

## N2 · The Stagehand family — act, extract, observe, agent

**Needs** — N1 · **Mode** `direct` · **Effort** `high` · **parallel-safe**
**Skills** — none

### Intent
Four action nodes, each wrapping one Stagehand method, each with a single multi-line
instruction field.

> Add them **one at a time**, each as its own prompt. Four sentences, not one prompt with
> four nodes in it — the `satisfies` check then tells you immediately which one is
> incomplete.

### The four

| Node | Wraps | Field | Outputs |
|---|---|---|---|
| **Act** | `act` — click, type, scroll | instruction, multiline | `success`, `message`, `url` |
| **Extract** | `extract` — read data described in the instruction | instruction, multiline | `extraction` |
| **Observe** | `observe` — find actionable elements matching the instruction | instruction, multiline | `matches`, `count` |
| **Agent** | `agent` — an autonomous multi-step task from one instruction | instruction, multiline | `success`, `message`, `completed` |

### Constraints
- Each is the same three edits as N1. Follow the convention in `AGENTS.md`; the prompt for
  each should be roughly: *"Add an `act` node — a Stagehand-powered action node with a
  single multi-line instruction field. It performs an action on the page using Stagehand's
  act method. Surface whether it worked, a short message, and the resulting URL as
  outputs. Follow our convention for adding a node."*
- All four fields are `multiline: true`. What goes in them is a sentence, not a value.
- All four need a page already open. Use `requirePage` from the contract — a step with
  nothing above it that navigated is a graph drawn wrong, and it should say so rather than
  opening a blank tab and failing vaguely a moment later.
- **Agent is the premium one.** Set `premium: true` on its registry entry now. Nothing
  consumes the flag until O1, and that is fine — it is a property of the node, declared
  where the node is declared.
- `observe` returns the whole match list plus a count. Do not narrow it to one match: a
  step wanting a single match can say so with a path — `{{ id.matches[0].selector }}`.
- `extract` asks for no schema, so it gets the default `{ extraction }` shape back. One
  output. Anything finer would have to be describable from the canvas first.

### Non-goals
Per-node model configuration. Schema-driven extraction. CUA mode. A step list output on
the agent node — it is long, it varies run to run, and nothing downstream would name it.

### Done when
After each node: `npm run typecheck` clean and the node appears in the palette without
any edit outside its three files. After all four: run
`start → open-url → act → extract`, and the extract step's output shows real page data in
the console.

### Watch for
- Adding the registry entry without the executor. That is a compile error by design —
  read it as the contract working, not as a problem.
- Writing four executors, then four registry entries, then four map lines. Do one node
  fully before the next; the error surface is far smaller.

---

## N3 · send-email — the node that needs no browser

**Needs** — N1 · **Mode** `direct` · **Effort** `high` · **parallel-safe**
**Skills** — `resend`

### Intent
An action node that sends an email. It is here to prove **I7**: a workflow made only of
nodes like this must never open a browser session.

### Constraints
- Same three edits.
- Three plain fields — `to`, `subject`, `body` (body multiline). No instruction field:
  there is no model interpreting these, so what is typed is what gets sent.
- **No `from` field.** Resend only sends from a verified domain, so the address is not a
  free choice and belongs in the executor, where it does not look like one.
- Never calls `context.browser()`. That is the acceptance criterion.
- One output: the email id. What a send has to say for itself is that it happened and what
  it can be looked up by; the recipient and subject are already on the node that typed
  them.
- A missing or malformed `to` is a `NodeInputError`.

### Non-goals
Templates, attachments, batch sends, delivery-status polling. HTML bodies — text, with
typed line breaks preserved.

### Done when
Run `start → send-email` alone. The email arrives, and **the Browserbase dashboard shows
no session created for that run.** That second half is the point of the unit. Then run
`start → open-url → send-email` and confirm exactly one session was created.

### Watch for
- An executor that calls `context.browser()` "just in case", or a run loop that opens the
  session up front. Either breaks the invariant and this unit is how you find out.
