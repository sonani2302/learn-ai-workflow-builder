# Track: Canvas — C1 · C2 · C3

The editor. C1 and C2 are single-player; C3 replaces the state layer underneath both with
a multiplayer one, which is why it comes last rather than first.

`AGENTS.md` already says to consult `reactflow.dev/llms.txt` rather than recall the API.
Every unit here depends on that being obeyed.

---

## C1 · The canvas, registry-driven

**Needs** — S2, G4 · **Mode** `direct` · **Effort** `high`
**Skills** — none

### Intent
The canvas region renders React Flow with a custom `step` node type. A Start node is on
it. What the node *looks like* — icon, accent colour, title — comes entirely from the
registry, so a node type the registry gains later renders without this file changing.

### Constraints
- `Canvas` in `features/workflows/components/canvas.tsx`, extracted from the shell's
  placeholder without changing the shell's layout.
- One custom node type, `step`, implemented in
  `features/workflows/components/step-node.tsx`. It reads `data.type`, looks the entry up
  in `nodeRegistry`, and renders that entry's `icon` inside a chip using its `accent`.
  **I1** — no `switch` on node type, no icon map in this file.
- A trigger node has a source handle and **no target handle**. Nothing connects into the
  thing that starts the graph.
- Edges: stepped path, arrow marker, `maxZoom = 1`. Reference `design/canvas.png`,
  `design/trigger-node.png`, and `design/action-node.png`.
- Theme: React Flow's `colorMode` follows the app theme, and the component must be
  **hydration-safe**. `next-themes` has no value on the server, so a naive read renders
  light on the server and dark on the client. Use a mounted flag via
  `useSyncExternalStore` — false during server render and hydration, true after mount —
  read `resolvedTheme`, and force `"light"` until mounted. Dark is the app default.
- Initial state for a workflow with no saved graph: a single Start node. A workflow with
  a saved graph loads it verbatim — **the stored shape is React Flow's shape**, so there
  is no adapter to write.

### Non-goals
Adding nodes (C2). Editing field values (C2). Saving (R1). Multiplayer (C3).

### Done when
Open a workflow: a Start node renders with its registry icon and accent, on a themed
canvas, and **the console shows no hydration warning** in either theme. Toggle theme —
the canvas follows. Temporarily add a second registry entry with a different icon and
accent, drop it into the initial nodes, confirm it renders correctly without editing
`step-node.tsx`, then revert.

That last check is the real acceptance test for this unit. It is what **I1** buys.

### Watch for
- **The hydration mismatch.** This is the single most likely defect in this unit and it
  was a real fix in the original build. Reading `theme` instead of `resolvedTheme`, or
  skipping the mounted flag, both produce it.
- Styling the node by hand instead of from `accent`. It looks the same today and stops
  working at N2.

---

## C2 · Palette and inspector

**Needs** — C1 · **Mode** `plan` → `direct` · **Effort** `high`
**Skills** — none

### Intent
The right region becomes a working editor: a palette of every node type the registry
knows, and — when a node is selected — its fields, editable, writing back into that
node's data.

### Constraints
- Both the palette and the canvas must reach the same React Flow store, and the palette
  lives outside the canvas. Wrap the workflow page in `ReactFlowProvider` **above both**.
- Palette items are generated from `nodeRegistry`. Adding a node type must add a palette
  item with no edit here. Reference `design/right-sidebar.png`.
- Clicking a palette item adds that node at the centre of the current viewport, id from
  `crypto.randomUUID()`.
- Repeated types are numbered so they stay distinguishable — `Act 1`, `Act 2`. The number
  is part of `title`, which is what the console will show later.
- **One trigger per graph.** A second attempt shows a sonner error instead of adding.
  (The graph validator also refuses this — see **I8** — but the editor should not let it
  happen in the first place.)
- Inspector, when exactly one node is selected: its registry `fields`, each rendered as
  a single-line input or a textarea according to the field's `multiline` flag, and marked
  with a red `*` when required. The flag lives on the field definition, not in a list of
  keys the editor keeps. Reference `design/node-editor-1.png` through
  `-3.png`.
- Field edits write into that node's `data.values`. The node on the canvas displays its
  fields and their current values — `design/node-data-1.png` through `-3.png`.
- Selecting a node auto-opens the inspector.
- A "Delete workflow" item: a server action scoped to the org that removes the row, then
  sends the user home. Disable the item while it is in flight. The shell passes
  `workflowId` down — the sidebar does not know which workflow it is in.

### Non-goals
Persisting the graph — nothing here writes to the database yet. Connection chips (R3).
Locking the Agent node (O1). Running anything.

### Done when
Add three nodes including two of the same type; they number correctly. Try to add a second
trigger; a toast refuses it. Select a node, type into its fields, watch the values appear
on the canvas node. Select a node with a multiline field and confirm it renders as a
textarea. Delete the workflow and land back on the index.

### Watch for
- `ReactFlowProvider` mounted inside the canvas. The palette then silently gets its own
  store and adding a node appears to do nothing.
- Hard-coding which fields are large. That belongs on the field definition — the editor
  reads the flag.

---

## C3 · Multiplayer

**Needs** — C2 · **Mode** `plan` → `direct` · **Effort** `xhigh`
**Skills** — `liveblocks-best-practices`, `clerk-backend-api`

### Intent
Two people with the same workflow open see each other's cursors, each other's avatars,
and each other's edits. A workflow's room is its id, and only members of the owning
organization can join it — enforced independently of the page that renders it.

### Constraints
- Replace the canvas's local node/edge state with Liveblocks storage. **Change the API,
  not the data** — the nodes and edges are the same shapes and the same behaviour;
  this unit swaps where they are held.
- `throttle: 16` on the room provider.
- **I4 — two independent levels, and both are required:**
  1. **Database.** `page.tsx` already returns not-found for a workflow outside the org.
  2. **Room.** An auth endpoint at `app/api/liveblocks/auth/route.ts` issues an **ID
     token** carrying the caller's `orgId` in `groupIds[]`. The token itself grants no
     permissions — the room decides.
  Build the endpoint on its own first: route file only, no wiring, no other files
  touched. Then wire it.
- Rooms are created server-side in the page with explicit access, and *all three* of
  these matter:
  ```ts
  await getLiveblocks().getOrCreateRoom(id, {
    defaultAccesses: [],                        // private by default
    groupsAccesses: { [orgId]: ["room:write"] },// opened to one org
    organizationId: orgId,                      // compartmentalized in the dashboard
  })
  ```
  Without the empty `defaultAccesses`, the room admits every authenticated user of the
  app. Without `organizationId`, every tenant's rooms pile into the same default org.
- User display info comes from Clerk through a `POST /api/liveblocks/users` route: takes
  `{ userIds }`, returns name and avatar **in the same order**, `null` for unknown ones,
  requires an authed user with an org. Build the route alone, then add `resolveUsers` to
  the provider inline — POST the ids, return the parsed response, return `undefined` on
  failure.
- Avatar stack on the canvas.
- Extract the Liveblocks client init into `lib/` so the provider and the server both use
  one.
- Pass the active org into the `OrganizationSwitcher` explicitly so a switch does not
  leave a stale `orgId` behind.

### Non-goals
Comments, threads, or notifications. Presence beyond cursors and avatars. Conflict UI —
Liveblocks resolves the canvas.

### Done when
Two browsers, two accounts in the same org, same workflow: cursors and avatars appear,
and a node moved in one appears in the other. Then, with an account in a **different**
org, open the same workflow URL — not-found. And with that account's ID token, attempt to
join the room directly: refused. Both halves of **I4** must be demonstrated separately.

### Watch for
- **Scoping the token but not the room.** A correct ID token against a room created with
  default accesses still admits everyone. The original build shipped this and had to
  clear rooms by hand afterwards. Create the room with `groupsAccesses` from the start.
- A `resolveUsers` implementation that returns results out of order, or drops unknown ids
  instead of returning `null` in place — both silently mislabel avatars.
- Rewriting node and edge behaviour while swapping the state layer. If the diff touches
  layout or interaction, it is doing two things.
