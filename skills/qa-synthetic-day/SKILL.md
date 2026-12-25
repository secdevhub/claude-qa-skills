---
name: qa-synthetic-day
description: >
  Run one simulated business day for a module of a multi-service system on a
  local, isolated stack, then prove with numbers whether the books of the
  different services agree. Finds the "compiles, deploys, silently wrong" class:
  a side effect that never arrives, arrives twice, or arrives with the wrong
  value, while every unit test and every single screen looks fine. Use when
  asked to "run a synthetic day", "reconcile a day", "cross-service books",
  "does billing match stock/ledger", or `/qa-synthetic-day <module>`.
  Read-only against product code: it finds and proves, it does not fix.
---

# /qa-synthetic-day — one simulated day, reconciled across services

Unit tests prove a service does what it was told. This proves the *services agree
with each other* after a realistic day, including the awkward cases (cancel after
paid, return after invoiced, same person twice). Output: a table of invariants
(expected vs actual) and numbered findings with repro steps.

If a `LOCAL.md` sits next to this file, read it first: it holds this system's start commands, ports, sign-in steps, truth-read endpoints and known traps. Never copy it into a public report.

## When not to use
Role/permission gating, load, time travel (month-end, year-end, clock changes),
and anything needing a second tenant or a second human approver are **not** covered
(see "What this does not cover"). Do not claim them.

## Inputs
`$ARGUMENTS` = the module to simulate. Optional scale (default 20 actors; scale to
200 only if the 20 reconcile cleanly and resources allow).

## Step 0 — Gates (stop and report if any fails)
1. Disk: note free space before the first build; set a hard stop (e.g. 6 GB) and check between stages. A run costs several GB (images, volumes, build output).
2. RAM: one build at a time; set a parallel limit that fits the machine (e.g. 2 heavy processes).
3. Ports: pick an alternate range; confirm each is free before binding. Never reuse the ports of anything already running.
4. Touch nothing you did not start: no existing container, volume, process, database or credential.
5. Local only. Use seeded local test accounts read from the project's own seed or example config. Never a real, shared or production credential. Never write a password into a script, snapshot or the report. If sign-in needs anything else, stop and ask the owner.

## Step 1 — Design before running (read-only, cheap)
Write a design doc first; it is the contract for the run.
1. **Journey table:** for each business journey (register → order → fulfil → bill → pay → refund/cancel), list every outbound side effect (events, HTTP calls, ledger postings, stock moves). Mark which are asynchronous.
2. **Truth sources:** for each fact (money billed, money collected, stock level, ledger balance, report counts) name the owning service and the *API or report* that reads it. If a fact has no readable surface, say so — that is itself a finding.
3. **Invariants:** write 10–15 equations (see pattern below).
4. **Scenario mix:** 20 actors, deliberately weighted to edge cases (see below).
5. **Pre-registered hypotheses:** things the code read makes you suspect. Each gets a probe and ends as *confirmed*, *refuted* or *not testable (why)*. Never promote a hypothesis to a finding without reproducing it.

## Step 2 — Isolated stack
- Scratch containers for database, broker, cache and identity provider, each on an alternate port, with a project name that makes cleanup one command. Throwaway volume. The project name must be new: confirm no container, network or volume already carries it before the first start, and stop if one does.
- Only the services the journeys touch (gateway + the owning services + whatever hosts the ledger). Start order: infrastructure → identity → platform/core service → ledger service → module service → gateway. Wait for each health endpoint.
- Turn on any asynchronous relay that is off by default, otherwise the cross-service half of the day never happens and everything "reconciles" trivially. Turn it on through the run's own environment or config override, not by editing committed configuration.
- Record every started PID and container id in a scratch file for teardown.

## Step 3 — Login
Use a scripted browser session once to sign in as a seeded local test user and save the session state; reuse it for all later calls (plain HTTP with the session cookie plus the anti-forgery token, read from wherever the app issues it — page meta tag, hidden form field or cookie — and sent back the way the app expects). If the identity provider forces second-factor enrolment, complete it on the scratch provider only, with a secret generated for this run (never a personal authenticator) that is discarded at teardown, and disclose that in the report.

## Step 4 — Data the run must create itself
Before the first write, confirm the base URL is the scratch gateway on its alternate port, not a shared or deployed host. Never rely on seed data being "enough". Through the product's own routes create: catalogue/items with cost and price, **opening stock via a route that does not need a second approver** (or say the approval step blocked you), price lists, staff/operators, locations, till/counter bindings, ledger mapping, customers/clients. Verify each by reading it back. Expect the first run to hit missing-config errors; every one of them is worth a line in the report (a fresh tenant that silently runs with zero prices is a finding).

## Step 5 — Scenario mix (20 actors)
~8 plain happy paths (cash, card, credit), ~4 refunds/returns, ~4 cancellations at different lifecycle points (before pay, after pay, after invoice), ~2 long-running orders or bookings crossing a day boundary or back-dated (only as data; nightly jobs are not run, see What this does not cover), ~2 duplicates (same person twice, same refund twice), plus one deliberate redelivery of an already-consumed event if the broker allows it; otherwise mark the replay invariant NOT RUN. The awkward cases are the point; a day of only happy paths proves nothing. Drive everything through the real routes, one script block per cluster, writing a JSON snapshot after each block.

## Step 6 — Reading the truth (never a privileged DB session)
A direct database session is not the service: different role, transaction and tenant setting. Under row-level security it can show zero rows (forced policy, no tenant set) or every tenant's rows (owner, superuser or bypass role), and either misleads. Read every number through the service's own list/report/API, with the same session a user would have. Before every read, poll until the outbox/queue is empty and its relay reports no pending work; if it cannot be polled, sleep several intervals and say so in the report. Take a snapshot after each cluster, then three reconcile checkpoints: (1) right after the last cluster, (2) after the queues drain, (3) after a further quiet minute. A number that moves between 2 and 3 is itself a finding.

## Step 7 — Invariants (pattern)
Express each as `expected = f(source A)`, `actual = g(source B)`, both read via API:
- documents: Σ billed in producer = Σ mirrored in consumer; every id exists on both sides
- money: ledger revenue = billed − refunds (both net of tax and discounts); ledger cash = cash collected − cash refunded = till expected closing − opening float
- stock: per item, issued − returned = net sale/return movements in the stock ledger (exclude opening and adjustment movements); no negative balances
- valuation: ledger inventory change = stock sub-ledger value change; cost of sales = value issued − restocked
- **physical ↔ money (the one that finds bugs):** per item, quantity billed − quantity credited = quantity issued − quantity returned
- reversals: each reversal reverses exactly one original; replaying an event applies once
- every journal balances; dead-letter queue and "variance" screens empty
- isolation: nothing appears under another tenant (needs a second tenant — else mark NOT RUN)
Passing sub-ledger-vs-ledger checks while the physical↔money check fails means both sides recorded the same wrong thing; do not stop at the easy equations.

## Step 8 — Reconcile and report
Table: `| Inv | Check | Expected | Actual | Result |` with PASS / FAIL / NOT RUN, plus counts (documents, journals, movements). Keep the reconcile script and re-run it at each checkpoint.
Finding format: `Fn [domain: money | stock | safety | statutory report | cosmetic — severity]` · exact repro steps · expected vs actual **numbers** · code location (file:line) · does it reproduce on the main branch (read the same code path there; do not assume) · why the other invariants did not catch it.
**Independent re-check:** a reviewer who did not run the day re-runs the reconcile script against the saved snapshots and re-reads each FAIL's code path, including on the main branch, before any finding is reported as confirmed.
Hypothesis table: one row each, verdict + numbers or "not testable because …".

## Step 9 — Teardown
Stop only the PIDs/containers you recorded; remove the scratch containers, network and volume; keep nothing running. Remove only by the recorded ids or the run's own project name. Never run a prune or any "remove all unused" command, and never delete build output or caches you did not create in this run. Report disk before/after (container runtimes free space lazily) and what build output remains. Save the design doc and scripts in the report folder; commit only if asked, never push unless asked. Never commit session state, test output with ids, or credentials.

## Traps (each cost time)
- **Auto-fulfil on create:** many "sale" routes complete the whole chain at creation, so "draft then void" scenarios are impossible as drafted — read the route first.
- **Anti-forgery tokens:** posts without the server-issued token are rejected. Depending on the framework the token is per session or per form, and the failure may be a 403 or a redirect with a flash message. Read the token fresh from the form when in doubt, and always check the outcome text.
- **Errors are redirects:** assert on the flash/outcome text, not just status.
- **Separation of duties:** approvals, cancels and verifies often forbid the same user. One seeded admin cannot complete them; use the product's single-user route where one exists, otherwise record NOT RUN.
- **Silent zero prices:** a missing price or fee item auto-creates at 0 and the flow "succeeds". Check amounts, not just success.
- **Config via save:** saving a settings form can flip an unrelated flag; read the flag before and after.
- **Duplicates on rerun:** a failed script rerun creates extra actors and documents. Reconcile from snapshot deltas, not absolute counts, or restart from a clean volume.
- **Relays off by default:** see Step 2.
- **Unit mismatch checks:** compare in the stock unit, not the sale unit.
- **Process hygiene:** background jobs started with `&` in a shell tool die or leak; write PIDs to files. Never use "stop all" commands of a shared build daemon.
- **Silence:** long stages with no output look like a hang to whoever is watching; post a one-line status between stages.

## What this does not cover
Role gating; load/concurrency; time travel (period close, year end, scheduled jobs); second tenant and second-approver flows unless you built them; partial fulfilment, order-void, third-party payers / credit accounts, transfers and anything else the scenario mix did not drive; report *content* beyond counts unless the report has a machine-readable surface. List in the report exactly which of these you did not run.
