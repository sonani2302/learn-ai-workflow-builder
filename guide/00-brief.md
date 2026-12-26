# 00 · The Brief

## What gets built

A multi-tenant web app where a team draws a browser-automation workflow on a shared
canvas and runs it. A workflow is a directed graph: one trigger, then action nodes
that open a page, act on it, read from it, or send an email. Running one executes the
nodes in dependency order against a single cloud browser session, streams each node's
status back onto the canvas as it goes, and leaves behind a log you can click through
and a video of the session you can watch back.

Two people editing the same workflow see each other's cursors and each other's edits.
Nothing crosses an organization boundary. The most expensive node is behind a plan.

## Domain model

| Concept | Where it lives | Notes |
|---|---|---|
| **Organization** | Clerk | The tenancy boundary. Everything below is scoped to one. |
| **Workflow** | Postgres row | `{ id, orgId, name, graph, createdAt, updatedAt }` |
| **Graph** | `jsonb` on the row | `{ nodes: StepNode[], edges: Edge[] }` — React Flow's own shapes, stored verbatim so a saved graph loads straight back onto the canvas |
| **StepNode.data** | inside the graph | `{ type, kind, title, values }`. `type` keys into the registry; `kind` and `title` are denormalized so the server can read a run's shape without loading the registry |
| **Node type** | `node-registry.ts` | The manifest: kind, label, icon, accent, input `fields`, `outputs` downstream nodes can reference, `premium` |
| **Executor** | `nodes/<type>.ts` | The function that runs one node. Bound to the registry by a `satisfies` contract |
| **Run** | Trigger.dev task | One graph, one browser session, publishing `RunStep[]` to run metadata as it goes |
| **Room** | Liveblocks | One per workflow, id = workflow id, admitted by org group |

## Stack, and why each piece is there

| Piece | Why this one |
|---|---|
| Next.js (App Router) + shadcn/ui | Server components put the org check next to the data fetch |
| Clerk (+ Organizations, + Billing) | Tenancy, auth, and plan entitlement from one source. Avoids inventing an org model |
| Neon Postgres + Drizzle | One `jsonb` column holds the whole canvas; no ORM ceremony around a graph |
| React Flow (`@xyflow/react`) | Its node/edge types *are* the storage format |
| Liveblocks | Multiplayer state for the canvas, with room-level access control that can carry an org group |
| Trigger.dev | A run outlives the request that started it, needs retries, and needs to stream progress back |
| Browserbase + Stagehand | Cloud browser plus natural-language `act` / `extract` / `observe` / `agent` |
| Resend | The one node that proves an executor need not touch a browser |
| Sentry | Errors and structured logs, web runtime only |

## The eight invariants

Units below reference these by number. They are the things that must stay true no
matter who — or what — writes the code. If a unit's output breaks one of these, the
unit is not done.

**I1 · The registry is the only description of a node type.**
Kind, label, icon, accent, fields, outputs, and premium status are declared once in
`node-registry.ts`. The run task and the canvas step node are registry-driven. Adding
a node never means editing either of them.

**I2 · A missing executor is a compile error, not a silent no-op.**
`nodeExecutors` is declared `satisfies Record<ActionNodeType, NodeExecutor>`, and
`ActionNodeType` is derived from the registry. Registering an action node without
writing its executor must fail `tsc`.

**I3 · Every read or write of a workflow is scoped by `orgId` in the query itself.**
Not by a check before the query. `getWorkflow(orgId, id)` matches on both columns, so
guessing an id in another org returns nothing rather than something you then filter.
A 404, never a 403 — an outsider should not learn whether the row exists.

**I4 · Room access is enforced twice, independently.**
The database decides whether the page renders. The Liveblocks room decides who it
admits, via an ID token claiming the caller's `orgId` as a group. The second holds even
for a client that never loaded the page.

**I5 · The graph type crosses the client/server line as a type only.**
The run task imports `WorkflowGraph` with `import type`, so it erases at build. The
registry manifest pulls in React and lucide; the task bundle must not.

**I6 · Node output is JSON, because it is serialized twice.**
Once into run metadata, once as the task's return value. An executor returns
`JsonObject`, not `unknown` and not a class instance.

**I7 · The browser belongs to the run, and is opened lazily.**
An executor is handed `browser: () => Promise<Stagehand>`, not a session. A graph made
only of nodes that never call it must never reach Browserbase. Whatever one step
navigates to is what the next step arrives on.

**I8 · Graph validation is one module, called twice.**
The editor calls it to show problems as they are made; the task calls it again before
running, because the run outlives the click that started it and a retry replays the
same payload. Same rules, no second implementation.

## Definition of done for the whole project

- `npm run typecheck` and `npm run lint` are clean.
- A signed-in user in org A cannot read, open, or join the room of a workflow in org B —
  verified by trying it.
- A workflow with `start → open-url → extract → send-email` runs to completion, each node
  paints its status live on the canvas, the console lists the run with per-step durations
  and outputs, and the run's browser session plays back.
- A cycle, a second trigger, or a stranded node is refused with a message naming what to fix.
- A non-pro org sees the Agent node locked and cannot create a workflow.
- Deployed, with the Trigger.dev task deployed against the same schema.
