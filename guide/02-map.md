# 02 · The Map

19 units in 6 tracks, 3 gates. The old playbook was 26 chapters in one line; this is a
graph, and the shape of the graph is where the time savings are.

## Dependency graph

```mermaid
graph TD
  G1[G1 Harness] --> G2[G2 Tenancy]
  G2 --> G3[G3 Persistence]
  G3 --> G4[G4 Contracts]
  G1 --> G4

  G3 --> S1[S1 Dashboard shell]
  G4 --> S2[S2 Editor shell]
  S1 --> S2

  G4 --> C1[C1 Canvas]
  S2 --> C1
  C1 --> C2[C2 Palette + inspector]
  C1 --> C3[C3 Multiplayer]

  G4 --> R1[R1 Run a graph]
  C1 --> R1
  R1 --> R2[R2 Live status]
  R2 --> R3[R3 Data passthrough]
  C2 --> R3
  R2 --> R4[R4 Console]

  R1 --> N1[N1 open-url]
  N1 --> N2[N2 Stagehand family]
  N1 --> N3[N3 send-email]

  C2 --> O1[O1 Billing gate]
  N2 --> O1
  R4 --> O2[O2 Observability]
  O2 --> O3[O3 Deploy]

  C1 -.-> GA{{Gate A · First light}}
  N1 -.-> GB{{Gate B · First run}}
  R2 -.-> GB
  O3 -.-> GC{{Gate C · Ship}}
```

## Tracks

| Track | Units | Character | Effort |
|---|---|---|---|
| **Ground** | G1 G2 G3 G4 | Strictly serial. G4 is the keystone — everything downstream reads its types | medium → xhigh |
| **Shell** | S1 S2 | App skeleton. Boring on purpose; almost entirely shadcn composition | high |
| **Canvas** | C1 C2 C3 | The editor. C3 is where tenancy gets hard | high / xhigh |
| **Runtime** | R1 R2 R3 R4 | The engine. R1 and R2 are the two units most worth getting right first time | xhigh → high |
| **Nodes** | N1 N2 N3 | Repetitive by design. If N2 is not nearly mechanical, G4 was under-specified | high |
| **Ops** | O1 O2 O3 | Vendor-driven. Skills do most of the work | medium |

## The critical path

```
G1 → G2 → G3 → G4 → C1 → R1 → R2 → N1 → [Gate B]
```

Nine units to a workflow that actually runs and paints its progress. Everything else —
the other five nodes, the console, replay, billing, multiplayer — hangs off that spine
and can be built in any order once it exists.

For comparison: the old playbook reached its first real execution at chapter 15 of 26,
and did not paint live status until chapter 18.

## What can run in parallel

Once **G4** is done, three things are independent and can run in separate worktrees or
separate sessions:

| Lane | Units | Touches |
|---|---|---|
| A | S1 → S2 → C1 → C2 | `app/`, `components/`, `features/workflows/components/` |
| B | R1 → R2 | `features/workflows/task/`, `actions.ts` |
| C | N1 → N2, N3 | `features/workflows/nodes/` |

They converge at Gate B. Lane C is the one worth farming out: after N1 establishes the
pattern, the four Stagehand nodes touch nothing but their own files and one registry
entry each.

**C3 (multiplayer) is deliberately late.** It rewrites how the canvas holds state. Doing
it before C2 means building the palette twice.

## The three gates

A gate is a point where you stop adding and verify what exists. Each is a single
observable, not a review.

### Gate A · First light — after C1
> Sign in, land in an org, create a workflow from the sidebar, open it, and see a canvas
> with a Start node on it that survives a page reload.

If this works, tenancy, persistence, routing, and the registry are all correct. If it
does not, do not proceed — everything downstream inherits the fault.

### Gate B · First run — after R2 + N1
> Draw `start → open-url`, set a URL, click Run. The Open URL node shows a spinner, then
> settles. A second run of a bad URL paints it red.

This is the vertical slice. Once it holds, the remaining ~10 units are additive and any
of them can fail without taking the system down.

### Gate C · Ship — after O3
> The full Definition of Done in `00-brief.md`, on the deployed instance, with the
> Trigger.dev task deployed against the same schema.

## Sequencing notes worth knowing before you start

- **G4 before anything visual.** The old build injected the node registry as a
  copy-pasted file at chapter 10, after the canvas already existed, and wrote the
  node-adding convention into `AGENTS.md` at chapter 19 — after five nodes had been
  written by hand. Writing both first is the single largest change in this guide, and it
  is what lets N2 be four sentences.

- **Build components where they will live.** The old build created the workflow nav in
  `components/`, then moved it to `features/workflows/components/` a step later. The
  feature-folder convention is stated in G1; obey it from the first file.

- **Wire the empty-state button in S1, not at the end.** It was left dangling until
  chapter 25 of the old book. It is four lines and it belongs with the thing it creates.

- **Declare outputs when you declare the node.** R3 needs every node's `outputs` list.
  N1–N3 each declare their own as part of the registry entry, so R3 has nothing to
  retrofit.
