# Track: Shell — S1 · S2

Two units of shadcn composition. Deliberately unglamorous. The only judgement calls are
where components live and what the sidebar does when it is collapsed.

Design references live in `design/`. Point at them by filename in the unit; do not
describe a layout in prose when a screenshot exists.

---

## S1 · Dashboard shell and the workflow list

**Needs** — G3 · **Mode** `direct` · **Effort** `high`
**Skills** — none

### Intent
A dashboard shell with a collapsible sidebar: the organization switcher at the top, the
user button at the bottom, and the org's real workflows in between. Creating a workflow
from either the sidebar or the empty state produces a row and navigates to it.

### Constraints
- Route group `(dashboard)` with its own `layout.tsx` holding the sidebar. The org gate
  from G2 is already on this layout — do not add a second one.
- `AppSidebar` is a **server** component. It calls `listWorkflows(orgId)` directly and
  passes the result down. No client-side fetch, no route handler.
- The workflow list is `features/workflows/components/workflow-nav.tsx` — a client
  component, in the feature folder, from the first commit. Do not create it under
  `components/` and move it later.
- One component owns both sidebar states, reading `useSidebar()`:
  - **Expanded** — the full list, each item a `Link` to `/workflows/{id}`, no per-item
    icon.
  - **Collapsed** — no list. A single workflow icon whose click opens a popover holding
    the list plus a New-workflow button. Let the popover trigger own its open state; do
    not track it yourself.
  - No custom components and no custom CSS to match the design — the existing sidebar and
    popover primitives are enough. Reference `design/app-sidebar.png`,
    `design/collapsed-app-sidebar.png`, and
    `design/collapsed-app-sidebar-workflow-list.png`.
- Active highlighting via `usePathname`, applied in **both** lists — they render the same
  items and it is easy to do one and forget the other.
- `createWorkflowAction` in `features/workflows/actions.ts`: takes a name, reads `orgId`
  from `auth()` and throws if absent, calls `createWorkflow`, revalidates the layout,
  redirects to `/workflows/{id}`. Names come from `generateSlug`, never from the user.
- The dashboard index page is the no-workflow-selected empty state
  (`design/no-workflow-selected.png`, built from the shadcn `empty` composition). **Its
  New-workflow button is wired in this unit**, calling the same action. A direct call, no
  optimistic update.
- Responsive: the sidebar behaves on mobile.

### Non-goals
The workflow page itself. Renaming or deleting a workflow — delete arrives with the
inspector in C2, where the menu that triggers it lives.

### Done when
Create a workflow from the sidebar and from the empty state; both land on
`/workflows/{id}` with the new name in the list and the item highlighted. Collapse the
sidebar and confirm the popover list works. Reload — the list is still there. Sign in as
a different org and confirm the list is empty.

### Watch for
- A server action passed into a client component. It has to be threaded as a prop through
  the server component that renders it; a client component cannot import it directly.
- Doing the active-state work in only one of the two lists.

---

## S2 · The editor shell

**Needs** — S1, G4 · **Mode** `direct` · **Effort** `high`
**Skills** — none

### Intent
The `/workflows/[id]` route exists with its full set of states, and renders a three-region
resizable shell: canvas, logs, inspector. All three are placeholders.

### Constraints
- Four files under `app/(dashboard)/workflows/[id]/`:
  - `page.tsx` — resolves `orgId`, calls `getWorkflow(orgId, id)`, `notFound()` on a miss.
  - `loading.tsx` — the spinner component.
  - `error.tsx` and `not-found.tsx` — the `empty` composition, matching the index page's
    empty state so the app reads as one thing.
- **I3**: a workflow id is a uuid. Reject anything that is not one *before* querying —
  Postgres throws on a malformed uuid rather than returning no rows. And return
  `notFound()`, never a 403: someone guessing ids should not learn whether a workflow
  exists in an org they are not in.
- `WorkflowShell` in `features/workflows/components/`, taking `workflowId`. Built with
  the resizable primitives and sized in **rem**, not percentages:
  - Horizontal group filling the space. Left panel `minSize 30rem`; right panel
    (inspector) `defaultSize 16rem`, `minSize 14rem`, `maxSize 36rem`.
  - Inside the left panel, a vertical group: top panel `minSize 18rem` (canvas), bottom
    panel `defaultSize 8rem`, `minSize 6rem` (logs).
- One label per region as placeholder content. No sub-components, no data fetching.

### Non-goals
React Flow. Anything that reads the workflow's graph. The inspector's contents.

### Done when
`/workflows/{a real id}` renders three labelled, draggable regions. `/workflows/nonsense`
and `/workflows/{a uuid from another org}` both render not-found. Killing the network
mid-navigation shows `loading.tsx`.

### Watch for
- Percentages. The panels are sized against content that has minimum sensible widths, and
  a percentage split collapses the inspector on a narrow window.
