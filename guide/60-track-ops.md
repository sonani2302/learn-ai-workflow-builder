# Track: Ops — O1 · O2 · O3

Vendor-driven. The agent skills know these products; the units say what to gate and what
to watch, not how the products work.

---

## O1 · The billing gate

**Needs** — C2, N2 · **Mode** `direct` · **Effort** `medium`
**Skills** — `clerk-billing`

### Intent
Organizations subscribe to a `pro` plan. The Agent node — the expensive one — is
pro-only, and so is creating a workflow at all.

> Four moves, each a sentence once the foundation exists. Do them in order; the gates are
> trivial and the foundation is not.

### Constraints
- **Configuration first, alone.** Enable Clerk billing for *organizations* and create a
  `pro` plan. No app code, no pricing screen in this step. On a dev instance Clerk
  provides a shared payment gateway, so checkout is testable without Stripe.
- **Then the surface.** A pricing page inside the `(dashboard)` route group so it sits in
  the dashboard layout, showing org plans and supporting checkout. Alongside it, one
  reusable hook in `features/workflows/hooks/` that answers *is the active org on pro*
  and can send someone to the pricing page to upgrade.
- **Then the node gate.** The palette in the right sidebar lists every node type. For a
  non-pro org the Agent node renders locked, and clicking it routes to upgrade instead of
  adding. Use the hook.
  - **The flag lives on the registry entry, not in a list of locked types here.** `premium`
    is already on the Agent node from N2. Making a second node premium must be one line
    in *its* entry — see **I1**. If this unit adds `if (type === "agent")` anywhere, it is
    wrong.
- **Then the creation gate.** Creating a workflow requires pro. Enforce it **server-side**
  in `createWorkflowAction` so it cannot be bypassed, and *also* on the New-workflow
  buttons so a non-pro org gets nudged rather than erroring. Both — the client check is
  courtesy, the server check is the gate.

### Non-goals
Usage metering, seat pricing, per-run limits, a free trial. Gating the Run button.

### Done when
As a non-pro org: the Agent node is visibly locked and clicking it opens pricing; the
New-workflow buttons route to pricing; and calling `createWorkflowAction` directly still
refuses. Subscribe through Clerk's checkout, and all three unlock without a redeploy.

### Watch for
- Gating only the button. The action is the gate; the button is a hint.
- A hard-coded node type in the toolbar. That is the invariant this unit is most likely
  to quietly break.

---

## O2 · Observability

**Needs** — R4 · **Mode** `direct` · **Effort** `medium`
**Skills** — `sentry:sentry-instrument`

### Intent
Errors and structured logs from the web runtime reach Sentry, with enough context to tell
which organization and which workflow a failure came from.

### Constraints
- Install via the vendor's own installer rather than hand-writing config — client, server,
  and edge runtimes, plus `instrumentation.ts` and a global error boundary.
- Instrument the places where a failure is otherwise silent: server actions, the route
  handlers (`liveblocks/auth`, `liveblocks/users`, `replays/[sessionId]`), and the data
  layer.
- **Do not instrument the Trigger.dev task.** It runs in a separate environment with its
  own log pipeline; wiring the two is a later, deliberate piece of work, not a side effect
  of this unit.
- Attach the signed-in user and active org so an error can be traced to a tenant. Never
  attach the graph itself — it can contain typed-in credentials.

### Non-goals
Performance tracing, session replay (Sentry's — the Browserbase one is R4), alert rules,
release health.

### Done when
Throw deliberately from a server action and from a route handler; both appear in Sentry
with user and org attached. Fail a run deliberately and confirm **nothing** from the task
environment appears — that is the check, not an omission.

### Watch for
- Instrumenting the task because it is where the interesting failures are. It is, and it
  is still the wrong environment for this unit.
- Logging request bodies wholesale. Node field values are user input and may hold secrets.

---

## O3 · Deploy

**Needs** — O2 · **Mode** `direct` · **Effort** `medium`
**Skills** — `trigger-getting-started`

### Intent
The app is deployed, and the Trigger.dev task is deployed against the same schema and the
same database.

### Constraints
- Two deployments, not one. The web app ships to the host; the task ships with
  `trigger deploy`. They are separate artifacts and they drift independently — a task
  built against an older `WorkflowGraph` will fail at run time with no build error.
- Environment matrix — set every one of these in **both** places, and note that the
  Trigger.dev secret key differs per environment:

  | Variable | Web | Task |
  |---|---|---|
  | `DATABASE_URL` | ✅ | ✅ |
  | `CLERK_SECRET_KEY` / publishable | ✅ | — |
  | `LIVEBLOCKS_SECRET_KEY` / public | ✅ | — |
  | `TRIGGER_SECRET_KEY` | ✅ (dev + prod values differ) | ✅ |
  | `BROWSERBASE_API_KEY` / project id | — | ✅ |
  | `RESEND_API_KEY` | — | ✅ |
  | `SENTRY_*` | ✅ | — |

- Deploy the task **after** any change to `node-registry.ts`, `node-contract.ts`, or the
  run task. Adding a node is a task deployment, not just a web deployment.
- Run the database migration against the production database before the first web deploy.

### Non-goals
Preview environments per branch, blue/green, a staging Trigger.dev project, CI.

### Done when
On the deployed URL: sign in, create a workflow, draw `start → open-url → send-email`,
run it, watch the nodes paint live, open the console, and play the replay back. That is
**Gate C** and the Definition of Done in `00-brief.md`.

### Watch for
- **Deploying the web app and forgetting the task.** The symptom is a run that queues and
  then fails on a node the deployed task has never heard of. If a node works locally and
  not in production, this is the first thing to check.
- Reusing the development `TRIGGER_SECRET_KEY` in production. Runs then land in the wrong
  environment and the dashboard looks empty.
- A second project pointed at the same Trigger.dev project ref. Its dev worker will pick
  up this app's runs and execute them with incompatible task code.
