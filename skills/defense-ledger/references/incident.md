# Incident handoff and recovery worksheet

## First response

If plausible harm is active, lead with ESCALATE and advise immediate contact with the designated incident lead through an approved independent channel. If normal identity or messaging is in doubt, use the pre-agreed fallback. Do not contact anyone yourself. Do not wait for an incident number, complete telemetry or a helper result.

Keep the handoff private and short. Use a form like this, omitting sensitive details.

> - **Decision and requested authority** — Who must decide what, by when?
> - **Observed** — UTC time or original zone, source ID, affected service alias and confirmed impact.
> - **Unconfirmed** — Plausible implication, competing explanation and the next distinguishing record.
> - **Evidence limits** — Missing intervals, clock skew, provenance, access restrictions and preservation owner.
> - **Proposed safeguard** — Narrowest reversible protection, dependencies at risk, approver, stop trigger and fallback.
> - **Next checkpoint** — Responsible role, update channel and next agreed review time or event.

Keep observations separate from causal claims. An alert alone does not establish a breach. For possible personal data exposure route impact assessment to the authorized privacy or legal lead under the organization's process. Do not assume jurisdiction or notification deadlines.

Ask the custodian to preserve original records under policy with source, acquisition time, integrity record, handling history and access controls. Work from a minimized copy. Avoid deletion, reboot, wiping, credential use, unapproved changes and public disclosure. If evidence preservation conflicts with immediate safety, flag the tradeoff to the incident authority. In safety-critical environments involve the operations safety owner.

## Decision checkpoints

1. **Bound impact.** Document first and last known observations, trusted baselines, impacted functions, unaffected evidence and unknown scope. Keep event, detection and report times distinct. State clock uncertainty.
2. **Containment proposal.** Compare a narrowly scoped temporary restriction with continued monitored operation. Describe expected risk reduction, customer impact, time limit, fallback access and rollback authority. If a privileged identity is implicated, use an independently trusted approver. Record proposed versus actually executed actions separately.
3. **Return criteria.** Request evidence of authorized remediation, trusted restore point, effective access review, dependency integrity, owner acceptance tests and functioning monitoring. Identify recurrence indicators, who can pause return, and a known-safe fallback. Do not infer eradication from silence.
4. **Learning.** Create a UTC timeline with references. Separate confirmed contributors from hypotheses. Assign prevention, detection and recovery follow-ups with proposed owners, due dates and a measurable retest. Keep unresolved items open across reviews.

## Recovery calculation

Use the service owner's clock definitions. Record target and observed values separately.

- RTO is the allowed duration to restore service. Compare end-to-end elapsed time from the agreed disruption start to validated service acceptance, including dependencies and checks.
- RPO is the allowed loss of recent data expressed in time. Compare the disruption reference with the last consistent, verified recovered point. Include reconciliation of business records. A backup job completion timestamp alone is insufficient.
- Missing targets, inconsistent clocks, invalid event ordering or an unverified restore point preclude a positive conclusion. Preserve timing bounds when uncertain. A missed known target remains a gap even when other measures are unknown.

Example in UTC on the same day. Disruption 09:00, last consistent point 08:48, file copy complete 09:18, service accepted 09:47. With RTO 40 min and RPO 15 min, elapsed time is 47 min (7 over) and data loss window is 12 min (3 within). Hold recovery sign-off. Ask the service owner to retest the full critical path in isolation and record both measures and integrity checks. A drill miss alone does not establish an active incident.
