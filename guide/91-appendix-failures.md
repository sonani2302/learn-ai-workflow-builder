# Appendix B · Failure playbook

Every entry here is a defect the original build actually shipped and then fixed. In this
guide each one is stated up front as a constraint in the unit that would otherwise
introduce it. This appendix is the index — use it when a symptom appears and you want to
know which unit owns it.

---

## Build-time

**The task bundle balloons, or the deploy fails on a client-only import.** → **R1**, **I5**
A value import of `nodeRegistry` anywhere in the run task's import graph drags React and
lucide into a server bundle. Import `WorkflowGraph` with `import type` so it erases, and
reach executors through `executorFor` rather than through the manifest.

**`drizzle-kit` fails to load the schema.** → **G3**, **I5**
Same cause, different tool. The `graph` column's `$type<WorkflowGraph>()` must come from a
type-only import, or the CLI tries to load the registry and everything it imports.

**A circular import between the registry and an executor.** → **G4**
Executors import the *contract*, never the registry. If an executor needs a type from the
registry, that type is in the wrong module.

**A run fails instantly and leaves no Browserbase session to inspect.** → **N1**
Stagehand logs through pino, which resolves a worker path at run time; the Trigger.dev
build bundles the package into one chunk and that path no longer exists, so the constructor
throws before any session opens. Construct with `disablePino: true` and pass your own
`logger`.

---

## Hydration and rendering

**"Text content did not match" on the canvas; the theme flickers on load.** → **C1**
`next-themes` has no value during server render, so React Flow renders light on the server
and dark on the client. Use `useSyncExternalStore` for a mounted flag, read
`resolvedTheme`, and force `"light"` until mounted.

**Adding a node type requires editing `step-node.tsx`.** → **C1**, **I1**
The node component is switching on type or holding its own icon map. It should look the
type up in the registry and render whatever it finds.

---

## Multiplayer and tenancy

**A user from another organization can join a workflow's room.** → **C3**, **I4**
Almost always: the ID token is scoped correctly but the room was created with default
accesses. A room needs `defaultAccesses: []` *and* `groupsAccesses: { [orgId]: [...] }` at
creation. Fixing the token alone leaves already-created rooms open — the original build
had to clear rooms by hand.

**Every tenant's rooms land in the same Liveblocks organization.** → **C3**
`organizationId` was omitted from `getOrCreateRoom`.

**Avatars show the wrong names.** → **C3**
`resolveUsers` returned results out of order, or dropped unknown ids instead of returning
`null` in place. The contract is: same order, same length, `null` for misses.

**`orgId` is stale right after switching organizations.** → **C3**
Pass the active organization into the switcher explicitly rather than letting it infer.

---

## The run

**Nodes jump from pending straight to done — the spinner never appears.** → **R2**
The metadata was not flushed after marking `running`, so `done` overwrote it before it was
ever pushed. This is invisible in the Trigger.dev dashboard: the run looks perfect.

**A failed node never turns red.** → **R2**
Same class. A thrown run returns no output, so flushed metadata is the *only* route the
failed state has to the canvas. Flush after marking `failed`, before the run stops.

**A node spins forever after the run ends.** → **R2**
The canvas is treating `status === "running"` as running without checking whether the run
is still live.

**The Start node shows as skipped forever, and its inspector says it never ran.** → **R4**
The loop hits `if (!executor) continue` while the step is still `pending`. Mark it `done`
and publish before continuing — the trigger does no work and has no output, so it should
read as completed.

**A retry shows stale statuses from the previous attempt.** → **R2**
Run metadata outlives an attempt. Rebuild the step list from the graph each attempt rather
than mutating what is there.

**A run executes a graph the user did not draw.** → **R1**
The action queued the task without saving the canvas first. Save, then trigger.

**A cycle gets retried repeatedly.** → **R1**, **I8**
A validation failure is not transient. Throw `AbortTaskRunError` so the retries are not
spent on a graph that will fail identically.

---

## Nodes

**A workflow with no browser nodes still opens a Browserbase session.** → **N3**, **I7**
Either the run loop opens the session up front, or an executor calls `context.browser()`
without needing it. N3's Done-when exists to catch exactly this.

**A page-reading node fails with something vague like "could not find the button".** → **N1/N2**
It was handed a blank tab because nothing upstream navigated. Use `requirePage`, which
fails early and says so: *"Act has no page to work on. Put an Open URL above it."*

**A registry entry exists but the node silently does nothing at run time.** → **G4**, **I2**
`ActionNodeType` was restated by hand instead of derived from the registry, so the
`satisfies` check has nothing to enforce.

---

## Console and replay

**The replay never loads.** → **R4**
Two common causes: fetching Browserbase client-side (the retrieval needs the secret key
and must be proxied), or reading the session id from live metadata rather than the run's
final output — the recording lags the session close and the id only exists once the run
has finished.

**Durations are missing on some steps.** → **R4**
Expected for the trigger and for any step the run never reached. Neither started, so
neither has a duration. Render the absence, do not fabricate a zero.

---

## Deployment

**A node works locally and fails in production.** → **O3**
The web app was deployed and the Trigger.dev task was not. Adding a node is a task
deployment, not just a web deployment.

**Runs queue but the dashboard shows nothing.** → **O3**
The development `TRIGGER_SECRET_KEY` is set in production, so runs land in the wrong
environment.

**Runs execute with code from a different project.** → **O3**
Another repo is pointed at the same Trigger.dev project ref, and its dev worker is picking
up this app's runs.

---

## Process

**The agent has been corrected twice on the same point.** → `01-protocol.md`
The session's context is now mostly failed approaches. `/clear` and restart the unit with
the correction folded in as a constraint.

**The agent keeps doing something `AGENTS.md` forbids.** → **G1**
The file is too long and the rule is lost in it. Prune, or convert the rule into a hook —
which is deterministic where `AGENTS.md` is advisory.

**Output is over-verified, over-explained, or wider in scope than asked.** → `01-protocol.md`
Check whether a prompt or `AGENTS.md` is asking for verification, thoroughness, or
delegation. On current models those instructions produce exactly this. Delete them rather
than rewriting them.
