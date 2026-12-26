# Track: Runtime — R1 · R2 · R3 · R4

The engine. R1 and R2 are the two units in this build where a wrong shape is most
expensive to undo, and both are `xhigh` for that reason.

R1 + R2 + N1 together are **Gate B**. Everything after is additive.

---

## R1 · Run a graph

**Needs** — G4, C1 · **Mode** `plan` → `direct` · **Effort** `xhigh`
**Skills** — `trigger-getting-started`, `trigger-authoring-tasks`

### Intent
Clicking Run saves the current canvas, queues a background task, and that task executes
the graph's nodes in dependency order against one browser session, feeding each node's
output nowhere yet but proving the loop.

### Constraints
- Trigger.dev installed and a task registered. Follow the setup the vendor emits and its
  critical rules; do not improvise the config.
- `features/workflows/task/run-workflow.ts`, payload `{ workflowId, graph }`.
- **I8** — the task calls `validateGraph` again, first thing. It does not trust the editor:
  the run outlives the click, the payload is whatever the browser sent, and a retry
  replays that same payload. A graph that fails validation throws `AbortTaskRunError` —
  it will not validate on the next attempt either, so do not spend retries on it.
- Walk `validation.order`. That is the point of sorting rather than only detecting a
  cycle — it is the one order that respects every connection on the canvas.
- **I7 — the browser belongs to the run and opens lazily.** Build one
  `browser: () => Promise<Stagehand>` closure per run: first call opens the session,
  every later call returns the same one. Hand it to every executor. A graph whose nodes
  never call it must never reach Browserbase.
- **I5 — `import type { WorkflowGraph }`.** The registry manifest imports lucide; the task
  bundle must not. `executorFor` is a real import, but it reaches executors without going
  through the manifest — keep it that way.
- Distinguish the two failure classes: `NodeInputError` is the node's own fields being
  wrong and is not worth a retry; anything else is the web being unreliable and is.
- Save before queueing. `saveWorkflowGraph(orgId, id, graph)` in `data.ts`, called from
  `runWorkflowAction`, then trigger. A run must execute what is on screen, and the
  canvas is not otherwise persisted yet.
- Tag the run with the workflow (`workflow:<id>`) — R2 subscribes by that tag, and adding
  it later means re-running to see anything.
- The right-hand region gets a Run button (play icon) wired to `runWorkflowAction`.

### Non-goals
Any executor — N1 writes the first one. Live status on the canvas (R2). Logs (R4).
Cancelling (O-adjacent; comes with the console work). At the end of this unit the run
walks the graph and does nothing at each stop, which is correct.

### Done when
Draw `start → open-url` with any URL. Click Run. In the Trigger.dev dashboard the run
completes, its log shows the nodes visited **in graph order**, and `executorFor` returned
null for the trigger without throwing. Reload the page — the graph you drew is still
there, because the action saved it. Then draw a cycle and click Run: the task aborts with
a message naming the problem, and does not retry.

### Watch for
- **Pulling the registry into the task bundle.** A value import of `nodeRegistry`
  anywhere in the task's import graph drags React and lucide into a server bundle. If the
  build size jumps, this is why.
- Opening the browser session at the top of the run instead of on first use. It bills for
  the time it sits idle and breaks the send-email-only case in N3.
- Trusting the editor's validation and skipping the server's.

---

## R2 · Live status

**Needs** — R1 · **Mode** `plan` → `direct` · **Effort** `xhigh`
**Skills** — `trigger-authoring-tasks`, `trigger-realtime-and-frontend`

### Intent
While a workflow runs, each node on the canvas shows what it is doing: a spinner and a
blue border while running, a destructive border if it failed. When the run ends, nothing
is left spinning.

### Constraints
- Define `RunStep = { nodeId, type, title, status }` with status
  `"pending" | "running" | "done" | "failed"`. Export it from the task module.
- Before running anything, build the **whole** list — every node in `order`, all
  `pending` — and publish it to run metadata under `steps`. The canvas then knows the
  shape of the run up front and can show a node as waiting rather than having it appear
  when reached.
- Rebuild that list per attempt rather than adding to it. Metadata outlives an attempt,
  and a retry re-walks the graph from the top; a carried-over list still holds the failed
  attempt's statuses.
- A step carries `type` and `title`, not just `nodeId`. The console (R4) reads a *run*,
  and a run from an hour ago describes the graph as it was then — the node it names may
  since have been retitled or deleted.
- Transitions: `running` before the executor, `done` after it returns, `failed` if it
  throws (then stop). Re-publish on every change.
- **Flush the metadata immediately after marking `running`, and again after `failed`.**
  This is the whole unit in one line. Without the first flush, `done` overwrites
  `running` before it is ever pushed and the spinner never appears. Without the second, a
  thrown run returns no output, so the flushed metadata is the only route the failed
  state has to the canvas.
- Also return the final steps from the task, so a successful run's finished state is
  guaranteed regardless of metadata timing.
- Client: `WorkflowRunsProvider` subscribes to the workflow's runs by tag, using a
  read-only public access token passed in as a prop. It exposes `useLatestRunSteps()`,
  returning the newest run's steps **plus whether it is still live** — preferring the
  run's final output steps and falling back to live metadata. Live means queued or
  executing.
- The page mints that token server-side, scoped to this workflow's run tag, ~1h, only
  after the org checks have passed — so it is never handed to a browser that was not going
  to be shown this workflow. Add an action to mint a replacement, so a long-open canvas
  does not go dark.
- `step-node.tsx` looks its own id up in `useLatestRunSteps()`. **Treat a node as running
  only while the run is live** — a run that ended with a node still marked `running` must
  not spin forever.

### Non-goals
Durations, outputs, or errors on a step (R4 extends `RunStep`). The console UI. Replay.

### Done when
Draw `start → open-url → open-url`. Run it. The two Open URL nodes spin **one at a time,
in order**, each settling before the next starts. Point one at an unreachable host and
run again: it goes red and the run stops. Reload mid-run and confirm status resumes from
metadata rather than starting blank. Leave the tab open past the token's life and confirm
a later run still paints.

### Watch for
- **The missing flush.** The most likely defect here, and it is invisible in the
  dashboard — the run looks perfect and the canvas simply never spins. If nodes jump
  straight from pending to done, this is it.
- Marking the trigger as skipped. It has no executor, but it should read as `done` — see
  R4's watch-list, where this surfaces as a visible bug.
- Subscribing before the run is tagged (R1 must have tagged it).

---

## R3 · Data passthrough

**Needs** — R2, C2 · **Mode** `direct` · **Effort** `high`
**Skills** — none

### Intent
A field can reference an earlier node's output by writing `{{ nodeId.path }}`. At run time
the placeholder is replaced with the real value. In the inspector, clickable chips insert
those placeholders so nobody types a node id by hand.

### Constraints
- `features/workflows/lib/interpolate.ts` — pure, no React, no Trigger.dev. Takes one
  field's text plus every node's output for this run keyed by node id, returns the text
  with each placeholder replaced. Resolves nested paths (`items[0].name`). A placeholder
  that resolves to nothing becomes an empty string; one that resolves to an object becomes
  its JSON.
- In the run loop: keep each node's result as you go, keyed by id, and interpolate a
  node's field values immediately before running it. Nodes already run in dependency
  order, so anything referenced has produced its output by the time you arrive.
- Each node declares its `outputs` in its registry entry — that is already the convention
  from G4, so by the time this unit runs there is nothing to retrofit.
- `features/workflows/hooks/use-upstream-connections.ts` — given the selected node,
  returns every output produced by any node **upstream of it**: the ready-to-insert
  `{{ }}` token, a friendly label (`Open URL 1 · Title`), and the source node's type so
  the UI can show its icon. Follow edges **all the way back**, not just direct parents,
  and recompute as edges change.
- Inspector gains a "Connections" section under the fields, shown whenever the hook
  returns anything. Each output is a chip with the source node's icon and its label.
  Clicking a chip inserts its token into whichever field was last focused — or the first
  field if none has been. Every field type, not only the large ones.

### Non-goals
Validating that a placeholder points at something real. Type-checking across nodes.
Autocomplete inside the field.

### Done when
Build `start → open-url → send a second open-url the first one's title`. Insert the chip
rather than typing it; the token appears in the field. Run, and the run log shows the
second node received the interpolated value, not the literal `{{ }}`. Connect a third
node two hops down and confirm it offers the first node's outputs too.

### Watch for
- A hook that only looks at direct parents. It works on a two-node graph and quietly fails
  on the graph anyone actually builds.
- Interpolating once at the start of the run instead of per node just before it runs.
  Upstream outputs do not exist yet at that point.

---

## R4 · The console

**Needs** — R2 · **Mode** `plan` → `direct` · **Effort** `high`
**Skills** — `trigger-realtime-and-frontend`

### Intent
The bottom region becomes a console: every run and its steps, with durations; click a step
to see what it produced or why it failed; click a run's replay row to watch that run's
browser session back.

> Three moves. Run them as one unit but land them in this order — data, list, inspector —
> and do not build UI against data that is not there yet.

### Constraints

**Data first.** Extend `RunStep` with everything the console shows: `durationMs`,
`startedAt` (epoch ms), `output`, `error`, and `usedBrowser`.
- `startedAt` paired with `durationMs` gives the step's window on the clock, which is what
  lets a replay be cut to the part of the session this step drove. A duration alone says
  how long, not when.
- `usedBrowser` is **recorded, not inferred from the node type** — whether a step opened a
  page is the executor's decision at run time and the registry does not declare it. A step
  that touched no page still has a clock window, and cutting the recording to it would
  show the previous step's page as if this one had done it.
- Also capture the Browserbase **session id** for the run and return it alongside the
  steps. Read it from the run's **final output**, not live metadata — the recording lags
  the session close, so it only exists once the run has finished.
- Expose all of it from `WorkflowRunsProvider`: every run, its steps, and its session id.

**Then the list.** A `LogsPanel` inside a `ConsolePanel` that owns selection. Each run,
and under it its steps: node icon, title, duration (`pretty-ms`). Spins while running,
red if failed, inactive if never reached. Click to select, click again to deselect.
Reference `design/logs-panel.png`.
- Reuse the existing accent-chip node icon rather than building a second one. Extract it
  to its own file so the logs panel and the inspector can both import it, and give it a
  `running` prop that puts the spinner **inside** the accent chip.

**Then the inspector.** An `InspectorPanel` beside the logs, rendered only while
something is selected: the step's output as formatted JSON, its error if it failed, or a
short note when there is nothing. Split the two with a **resizable** group and a drag
handle, not a flex split. Reference `design/logs-with-output-panel.png`.

**Replay.** A route at `app/api/replays/[sessionId]` retrieves the session's HLS playlist
through the core Browserbase SDK — **not Stagehand** — and returns it. It needs the secret
key, so it must be proxied server-side, and it is available only to the signed-in org.
Browserbase answers not-ready until the recording exists; pass that through, and have a
`SessionReplay` component poll until ready, then play it with `hls.js`.
Add a single "Replay" row under each finished run that has a session id. It sits with the
step rows and selects the same way, but it stands for the whole run — so selection becomes
*either* a step *or* a run's replay, one at a time.

Add the Browserbase observability pointer to `AGENTS.md` before starting:
```md
## Browserbase observability
Session recordings, replays, live view, and logs come from the core Browserbase SDK
(`@browserbasehq/sdk`) — not Stagehand. Consult
https://docs.browserbase.com/platform/browser/observability
Session replay (retrieving a recording as an HLS playlist) is documented at
https://docs.browserbase.com/platform/browser/observability/session-replay
Retrieval needs the secret API key, so it must be proxied server-side.
```

### Non-goals
Filtering or searching runs. Retrying a single step. Exporting. Trimming the replay to one
step's window — `startedAt` and `usedBrowser` make it possible later; this unit does not
do it.

### Done when
Run a three-node workflow. The console lists the run with all three steps, correct
durations, the trigger reading as **done** rather than skipped. Click a step: its output
renders as JSON. Force a failure: that step is red and its error shows. Drag the divider
between logs and output. When the run finishes, a Replay row appears; select it and the
session video plays.

### Watch for
- **The trigger showing as skipped forever.** It has no executor, so the naive loop
  `if (!executor) continue` leaves it `pending` and its inspector says it never ran. Mark
  it `done` and publish before continuing — it does no work and has no output, so it
  should read as completed.
- Fetching the replay client-side. The retrieval needs the secret key; it must be proxied.
- Reading the session id from live metadata. It is not there — only in the final output.
