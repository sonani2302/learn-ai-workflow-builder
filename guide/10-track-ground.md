# Track: Ground — G1 · G2 · G3 · G4

Strictly serial. Four units, and by the end of them the project has no features and no
UI worth looking at — but every type that the rest of the build depends on exists, and
the compiler is enforcing the two rules that matter.

---

## G1 · Harness and standing instructions

**Needs** — nothing · **Mode** `direct` · **Effort** `medium`
**Skills** — none

### Intent
A Next.js app with shadcn/ui installed, a working `typecheck` / `lint` / `format` script
set, and an `AGENTS.md` that tells every future agent how to behave in this repo. Nothing
is rendered yet beyond the default page.

### Constraints
- Package scripts must include `typecheck` (`tsc --noEmit`), `lint`, and `format`.
  Every later unit's Done-when leans on the first of these.
- `AGENTS.md` contains the standing instructions verbatim from `01-protocol.md`, plus
  the folder convention below. `CLAUDE.md` is a symlink to it, so one file serves both.
- State the folder convention now, in `AGENTS.md`:
  - `app/` — routes only. Route groups `(auth)` and `(dashboard)`.
  - `features/<feature>/` — everything owned by one feature: `components/`, `lib/`,
    `hooks/`, `nodes/`, `data.ts`, `actions.ts`.
  - `components/ui/` — shadcn primitives, unmodified. `components/` root — only
    genuinely app-wide shells.
  - `lib/` — cross-feature infrastructure clients (db, third-party SDK singletons).
- Install sonner and mount `<Toaster />` in the root layout. Several later units
  surface errors through it and none of them should have to add it.

### Non-goals
Auth, database, any feature code, any styling decisions beyond the shadcn defaults.

### Done when
```bash
npm run typecheck && npm run lint && npm run build
```
all pass, and `cat CLAUDE.md` shows the contents of `AGENTS.md`.

### Watch for
- A bloated `AGENTS.md`. If it is longer than the standing instructions plus the folder
  convention, cut it. A long file gets ignored wholesale, which is worse than a short
  one that is incomplete.

---

## G2 · Identity and tenancy

**Needs** — G1 · **Mode** `direct` · **Effort** `medium`
**Skills** — `clerk-setup`, `clerk-orgs`

### Intent
Clerk with organizations enabled. Signed-out users are sent to sign in; signed-in users
without an active organization are sent to choose one; only past both does anything
under `(dashboard)` render.

### Constraints
- Auth UI lives on its own pages under an `(auth)` route group — sign-in, sign-up, and
  `/choose-organization`. The root layout holds `ClerkProvider` and nothing else. No
  headers, no conditional sign-in buttons in a layout.
- The organization gate is enforced in `app/(dashboard)/layout.tsx`, once. No page below
  it re-checks. Later units are written assuming `orgId` is present — see **I3**.
- Use the Clerk agent skill for the middleware/proxy shape. This Next.js version's
  conventions differ from training data; do not hand-roll it.

### Non-goals
Roles or permissions within an organization. Invitations. Custom auth UI — the Clerk
components are fine. Billing (that is O1).

### Done when
Signed out, `/` redirects to sign-in. Signed in with no active org, `/` redirects to
`/choose-organization`. Signed in with an org, `/` renders. Verify all three.

### Watch for
- Putting the org check in a page rather than the layout. Every later unit that reaches
  for `orgId` will then need its own fallback, and one of them will forget.

---

## G3 · Persistence, org-scoped by construction

**Needs** — G2 · **Mode** `direct` · **Effort** `high`
**Skills** — `neon-postgres`

### Intent
A Neon Postgres database, Drizzle wired to it, a `workflows` table, and a data module
whose every function is scoped to one organization by the query itself.

### Constraints
- Schema:

  | column | type | null | default |
  |---|---|---|---|
  | `id` | uuid | no | random |
  | `org_id` | text | no | — |
  | `name` | text | no | — |
  | `graph` | jsonb | yes | — |
  | `created_at` | timestamptz | no | now |
  | `updated_at` | timestamptz | no | now, `$onUpdate` |

- `graph` is nullable — a workflow exists before its canvas has ever been saved.
- **I3**: every function in `features/workflows/data.ts` takes `orgId` as its first
  argument and puts it in the `where` clause. Not a check afterwards. `getWorkflow`
  matches on `id` **and** `org_id` and returns `undefined` for a miss.
- `data.ts` starts with `import "server-only"`.
- Functions for this unit: `listWorkflows`, `getWorkflow`, `createWorkflow`,
  `deleteWorkflow`. `saveWorkflowGraph` comes in R1, when there is a graph to save.
- Add a `generateSlug` helper (`unique-names-generator`, adjective + animal, hyphenated —
  `brave-otter`) under `features/workflows/lib/`. Names are generated, never asked for.

### Non-goals
Any UI. Server actions — those need a caller, and the caller arrives in S1.

### Done when
`npm run db:push` succeeds, `npm run db:studio` shows the table, and `npm run typecheck`
is clean. Insert one row by hand in Studio; `listWorkflows` with the wrong `orgId`
returns `[]`.

### Watch for
- Typing the `graph` column against a type that imports React. See **I5** — when G4
  defines `WorkflowGraph`, the schema must import it with `import type` so `drizzle-kit`
  never loads the registry, and through it lucide.

---

## G4 · The contracts ★ keystone

**Needs** — G3 · **Mode** `plan` → `direct` · **Effort** `xhigh`
**Skills** — none

> This is the unit the rest of the guide is built around. Nothing here renders and
> nothing here runs. What it produces is a set of types precise enough that adding the
> sixth node later is four sentences instead of a chapter.
>
> Read `00-brief.md` before starting. Every constraint below is an invariant from it.

### Intent
Write the whole node system's type surface, the graph validator, and the convention
document — before a single node, canvas, or executor exists. Exactly one node type is
registered at the end of this unit: `start`, the trigger, which does no work.

### Constraints

**`features/workflows/nodes/node-registry.ts`**
- Types: `StepNodeKind` (`"trigger" | "action"`), `NodeField` (`key`, `label`,
  `placeholder?`, `multiline?`), `NodeOutput` (`path`, `label`), `NodeDefinition`
  (`type`, `kind`, `label`, `icon`, `accent`, `fields`, `outputs`, `premium?`).
- `nodeRegistry` is an object literal closed with
  `satisfies Record<string, NodeDefinition>` — the literal keeps its keys, the
  `satisfies` checks their shape.
- Derive, do not restate: `NodeType = keyof typeof nodeRegistry`, and
  ```ts
  type ActionNodeType = {
    [K in NodeType]: (typeof nodeRegistry)[K]["kind"] extends "action" ? K : never
  }[NodeType]
  ```
  This mapped type is what makes **I2** work. Do not maintain a hand-written union.
- `StepNodeData = { type, kind, title, values: Record<string, string> }`. `kind` and
  `title` are denormalized on purpose: the server reads a run's shape without loading the
  registry, and a run from an hour ago describes the graph as it was then.
- `WorkflowGraph = { nodes: StepNodeType[]; edges: Edge[] }`, where `Edge` stays React
  Flow's own type. Storage format equals render format — see the Brief.
- Register `start` only: kind `trigger`, no fields, no outputs.

**`features/workflows/nodes/node-contract.ts`**
- `JsonValue` / `JsonObject`, and `NodeExecutor = (ctx, values) => Promise<JsonObject>`.
  JSON, not `unknown` — see **I6**.
- `NodeRunContext = { browser: () => Promise<Stagehand>; runId: string; nodeId: string }`.
  A *function* returning the session, not the session — see **I7**.
- `NodeInputError extends Error`, for failures caused by the node's own fields. The run
  loop treats it as non-retryable: a URL that was empty will still be empty next attempt.
- `requirePage(stagehand, node)` — returns the active page or throws `NodeInputError`
  naming the node. Lives here so every page-reading executor does not keep a copy.
- **This module imports neither the registry nor any executor.** The registry imports
  executors and executors import this; a back-reference would close a cycle.

**`features/workflows/nodes/node-executor.ts`**
- ```ts
  export const nodeExecutors = {} satisfies Record<ActionNodeType, NodeExecutor>
  ```
  Empty and valid, because no action node is registered yet.
- `executorFor(type: NodeType): NodeExecutor | null` — null for the trigger. Returning
  null rather than throwing keeps "nothing to run" a normal answer for a loop that walks
  every node including the one that begins the graph.

**`features/workflows/lib/validate-graph.ts`**
- Pure. No React, no database, no `server-only` — **I8** requires both the editor and
  the task to call it.
- Returns `{ ok: true, order: string[] } | { ok: false, issues: GraphIssue[] }`. On
  success it returns the topological order, because sorting is what the run loop needs
  and checking for a cycle alone would throw that away.
- Collects **every** issue rather than stopping at the first, so one pass through the
  editor fixes all of them.
- Issue codes, all seven: `empty`, `dangling-edge`, `no-trigger`, `multiple-triggers`,
  `trigger-has-input`, `cycle`, `unreachable`. Each issue carries a message written to be
  shown as-is, plus `nodeIds` and `edgeIds` so the canvas can highlight.
- Order of checks matters: filter dangling edges out **first**, then run the rest against
  the graph that remains. An edge pointing at a deleted node makes `toposort` throw about
  an unknown node, which would mask everything else.
- Use `toposort.array` over *every* node id, not only connected ones.

**`AGENTS.md` — add this section**
```md
# Adding a workflow node

Three edits, all under `features/workflows/nodes/`:

1. the impl file (e.g. `open-url.ts`) — the node's executor logic,
2. register it in `node-executors.ts` — the `satisfies` contract makes a missing
   executor a compile error for action nodes,
3. add its manifest entry in `node-registry.ts` — kind, label, icon, accent, its
   input `fields`, and the `outputs` downstream nodes can reference.

The run task and the canvas step node are registry-driven — never touch them to add
a node.
```

### Non-goals
Any executor. Any component. Anything that reads or writes the database. The `premium`
flag is *declared* in `NodeDefinition` but nothing consumes it until O1 — that is
intentional, not an oversight.

### Done when
Three checks, all of them mechanical.

**1 · It compiles.** `npm run typecheck` is clean.

**2 · The contract proof.** Temporarily add this entry to the registry:

```ts
probe: { type: "probe", kind: "action", label: "Probe", icon: Globe,
         accent: "", fields: [], outputs: [] },
```

`npm run typecheck` must now **fail**, naming `nodeExecutors` and a missing `probe`.
Remove the entry and confirm it passes again. Paste both outputs as evidence.

**3 · The validator answers.** A scratch script that calls `validateGraph` on an empty
graph, two triggers, a two-node cycle, and a valid `start → a → b`, printing the issue
code(s) or the order for each. Delete the script afterwards.

### Watch for
- **Restating `ActionNodeType` by hand.** It compiles, it looks identical, and it silently
  stops enforcing anything the moment someone adds a node and forgets to update it.
  Derive it from the registry.
- **A cycle between the registry and the executors.** The registry imports executors for
  nothing — it holds icons and field lists. Executors import the *contract*. If you find
  yourself importing `node-registry` from an executor to get a type, that type belongs in
  `node-contract`.
- **`validateGraph` reaching for `server-only`** or a database client. It runs in the
  browser too.
