# 03 · Start here

How to take this folder into an empty directory and build the project with a coding
agent. Everything on this page is done once, before G1.

## What you carry across

Two folders from the old repo, and nothing else:

| Copy | Why |
|---|---|
| `guide/` | The spec. The agent reads it during the build |
| `design/` | 20 reference screenshots. S1, S2, C1, C2 and R4 name specific files in here |
| `.claude/skills/` + `skills-lock.json` | The vendor skills the units load. Copying is safer than re-resolving them — you get the exact versions this guide was written against |
| `.claude/settings.local.json` | Optional. The permission allowlist, so you approve fewer routine commands. Prune anything you don't recognise |

**Do not copy** `app/`, `features/`, `components/`, `lib/`, `AGENTS.md`, `package.json`,
`.env.local`, `.mcp.json`, or `trigger.config.ts`. The point is to rebuild those. Carrying
`AGENTS.md` in particular would skip G1, which is where the standing instructions are
supposed to be written and understood.

> ⚠️ **Never copy `.mcp.json`.** It pins a Trigger.dev **project ref**, and two projects
> sharing one ref is a real failure mode: the other repo's dev worker will pick up this
> app's runs and execute them against incompatible task code. R1 creates a new project and
> writes its own ref.

## Day zero: accounts and keys

The units assume these exist when they run. Creating them all up front takes about twenty
minutes and stops a unit stalling halfway through. Free tiers cover the whole build.

| Service | First needed by | What you need |
|---|---|---|
| **Clerk** | G2 | `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY`. Enable **Organizations** on the instance |
| **Neon** | G3 | `DATABASE_URL` (pooled). Keep `DATABASE_URL_UNPOOLED` too — migrations want it |
| **Trigger.dev** | R1 | A **new project**, its ref, and `TRIGGER_SECRET_KEY` (dev and prod values differ) |
| **Liveblocks** | C3 | `LIVEBLOCKS_SECRET_KEY`, `NEXT_PUBLIC_LIVEBLOCKS_PUBLIC_KEY` |
| **Browserbase** | N1 | `BROWSERBASE_API_KEY`, `BROWSERBASE_PROJECT_ID` |
| **Resend** | N3 | `RESEND_API_KEY`, plus one verified sending domain |
| **Sentry** | O2 | `SENTRY_DSN`, `NEXT_PUBLIC_SENTRY_DSN`, `SENTRY_AUTH_TOKEN` |
| **Clerk Billing** | O1 | No key — configuration on the Clerk instance. A dev instance gives you a shared payment gateway, so checkout is testable without Stripe |

There is **no separate model API key**. Stagehand runs with `env: "BROWSERBASE"` and gets
its model through the Browserbase project, so `BROWSERBASE_API_KEY` and
`BROWSERBASE_PROJECT_ID` are the whole of it.

Put them in `.env.local` as you go. Add each one when its unit asks, not before — an unused
key in the file is a key you can't tell is wrong.

## Bootstrap

```bash
mkdir workflow-builder && cd workflow-builder
cp -r ../AI-workflow-builder/guide .
cp -r ../AI-workflow-builder/design .
mkdir -p .claude
cp -r ../AI-workflow-builder/.claude/skills .claude/
cp ../AI-workflow-builder/skills-lock.json .
git init && git add -A && git commit -m "Guide, design references and skills"
```

That commit matters: it is the state you can always `git reset --hard` back to when a unit
goes sideways.

The directory now holds only `guide/`, `design/`, `.claude/` and `skills-lock.json`.
`create-next-app` merges into it happily — none of those names collide. If your version
refuses anyway, scaffold into a sibling directory and move the four items in afterwards.

## The kickoff prompt

Open the agent in that directory and send exactly this:

```text
Read @guide/README.md, @guide/00-brief.md and @guide/01-protocol.md.

Then execute unit G1 from @guide/10-track-ground.md. This directory currently holds
only guide/, design/, .claude/skills/ and skills-lock.json — scaffold the app into it
and leave those four alone.

Follow the constraints exactly. Stop at Done-when and show me the evidence.
```

Three things that prompt is doing, and why each is there:

- **README, brief and protocol first, once.** The brief carries the eight invariants that
  every later unit cites by number; the protocol carries the standing instructions and the
  rule about what not to say. Read once at the start, they inform everything after.
- **It names the unit and its file** rather than pasting the unit's text. The agent reads
  it, so the unit stays a single source you can edit between runs.
- **It states the stopping point.** Without that the agent rolls into G2, and you lose the
  gate.

## The loop, unit by unit

After G1, every unit is the same three moves.

**1 · Run it.** One unit per session. `/clear` first.

```text
Read @guide/01-protocol.md and @guide/40-track-runtime.md, then execute unit R2.
Follow the constraints exactly. Stop at Done-when and show me the evidence.
```

Swap the track file and the unit id. `02-map.md` has the dependency graph if you want to
check what a unit needs first — or open the Units view of the HTML and read the **Needs**
chips.

**2 · Check the evidence.** The Done-when is a command or a one-minute observation. Read
the actual output. Never accept "I verified it works."

**3 · Commit, then clear.**

```bash
git add -A && git commit -m "R2 — live status"
```

One commit per unit gives you a clean revert boundary and a history that reads like the
guide.

## Rules that keep it on the rails

- **`/clear` between units.** Context from the last unit is noise for the next one, and
  performance degrades as the window fills.
- **Two corrections and stop.** If you have corrected the agent twice on the same point,
  the session is now mostly failed approaches. `/clear`, and re-run the unit with the
  correction added to the unit file as a **constraint**. Editing the guide is expected —
  it is a working document.
- **Don't add encouragement.** No "be thorough", no "double-check your work", no "make sure
  you verify". `01-protocol.md` § *What not to say* explains why each of those now makes
  the output worse. If quality is short, raise `effort`; if scope is wrong, add a non-goal.
- **Plan mode only where the unit says `plan`.** G4, C2, C3, R1, R2 and R4. Everywhere else
  it is overhead.
- **Set `effort` per unit.** The unit states it. `xhigh` on G4, C3, R1 and R2; `medium` on
  the vendor-wiring units; `high` for the rest.

## At the gates

Three points where you stop adding and verify what exists. They are in `02-map.md` with
their observables. Do not carry on past a failed gate — everything downstream inherits the
fault.

| After | Gate | You should be able to |
|---|---|---|
| C1 | **A · First light** | Create a workflow, open it, see a Start node that survives a reload |
| R2 + N1 | **B · First run** | Draw `start → open-url`, hit Run, watch it spin then settle; a bad URL paints red |
| O3 | **C · Ship** | Do the whole Definition of Done on the deployed instance |

## Running in parallel

Once G4 is done, three lanes are independent and can run in separate worktrees or separate
sessions — see *What can run in parallel* in `02-map.md`. Lane C (the nodes) is the one
worth farming out: after N1 sets the pattern, each Stagehand node touches only its own
three files.

If you are working solo, ignore this and go down the critical path. Parallelism costs
coordination, and nine units gets you to a running workflow either way.

## Reading the guide as a human

`guide/ai-native-build-guide.html` is the same content as a browsable page: four views,
search, track filters, the dependency graph with hover-to-trace, and a progress tracker
that remembers which units you have finished. Open it alongside the terminal — the agent
reads the Markdown, you read the page.
</content>
