---
name: delivery-resume
description: Reconcile interrupted delivery state and bounded recovery without replaying side effects.
---

# delivery-resume

Read the delivery contract, state, candidate, lock and evidence; check branch and dirty tracked worktree without discarding changes. Reconcile partially completed side effects before retrying. Preserve models, counters, last verified revision and next action; no silent model fallback. Limit transient retries to two per operation and repairs to three per slice unless an authorized policy changes them. Persist a blocker on exhaustion. The current state module is only a primitive and does not implement full reconciliation or budget enforcement.
