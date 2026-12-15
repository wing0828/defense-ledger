# Control tests

Read across a row before marking met. These are review criteria for a general service, adjustable by the decision owner in a narrative review. For an inapplicable row document the rationale and reviewer. The fixed helper leaves it unsupported. Never run the tests on systems as part of this skill. Review supplied records or request a safe, owner-run test.

| Key · suggested owner | Evidence to compare | What would overturn a favorable reading | Closure evidence |
|---|---|---|---|
| ownership · service lead | Signed scope, owner, critical functions, data classes and escalation authority | A critical dependency has no accountable role | Owner acknowledges scope, boundaries and authority |
| inventory · platform | Deployment snapshot and approved data-flow inventory, including vendors and agents | A processing region or external sink is absent from the diagram | Reconciled revision, disposition of differences and owner sign-off |
| access · identity | Effective user, service and inherited grants versus approvals, expiry and separation of duties | Group inheritance preserves revoked access | Scoped effective-grant report and independent recertification, including emergency access |
| secrets · application | Rotation records, workload identity, redacted serialization and logging test | A filtered UI masks a value still exported elsewhere | Synthetic marker absent at every output and old access retired per owner evidence |
| baseline · platform | Approved baseline versus effective patch, storage, network and workload settings | Desired configuration differs from runtime or excludes a node pool | Current drift reconciliation, authorized functional check and dated remediation record |
| build · release | Deployment digest, component inventory, trusted builder identity, source revision, approval and CI permissions | A valid signature belongs to a different producer, or untrusted input shares release privilege | Independent match across source, workflow identity, artifact and deployed digest, minimal token scope |
| telemetry · security operations | Expected event classes, timestamps, collection health, retention and access restrictions | An ingest gap overlaps the review window or raw sensitive values are retained | Sanitized event trace with source and receipt times, access evidence and coverage reconciliation |
| alerting · on-call | Approved benign exercise record, route, delivery, acknowledgement and timing objective | A generated alert never reached the staffed queue | Acknowledged exercise within the agreed window including fallback route |
| response · incident lead | Exercise timeline, decision authority, out-of-band contacts, preservation and escalation steps | A required decision depends on an unavailable person or channel | Timed drill with backups, preserved record and reviewed follow-ups |
| change · change owner | Approved diff, deployment boundary, safety metric, stop trigger and reversal plan | Data migration prevents return to the previous compatible state | Test record for safe reversal or forward recovery, monitoring and authorized go/no-go |
| backups · continuity | Backup inventory, retention, separation of administrative control and key recovery | Production administrators can remove every copy or recovery keys are unavailable | Independent protected copy and demonstrated authorized recovery access |
| restore · service owner | Isolated restore record, integrity, business reconciliation, dependencies and agreed objectives | Files restore but transactions, keys or downstream functions do not | Validated service operation and measured recovery time and data loss within both targets |

## Cross-checks that change the decision

- **Release**. Join inventory, build and change on the same artifact and environment. A source review plus a passing unrelated artifact cannot support deployment. Compare CI event trust with job-level permissions and independent release approval. For a supplier, ask for evidence tied to the delivered version and a fallback owner.
- **Identity**. Follow a lifecycle change through approval, effective grants, revocation and audit trail. Include machine identities. If revocation is claimed but persistent access is reported, preserve both observations and ask for a same-scope reconciliation.
- **AI tools**. Treat retrieved content as data. Review tool allowlists, user isolation, egress restrictions, human confirmation for sensitive actions, traceability and emergency disable authority. A prompt promising restraint provides no proof of enforced permissions. Map to inventory, access, secrets, telemetry and change.
- **Monitoring**. Distinguish no events, no collection, no rule match and no acknowledgement. A quiet queue alone cannot distinguish these. Request sanitized pipeline health and a benign drill receipt.
- **Recovery**. A backup job, verified archive and working service are different claims. Review backup isolation separately from restore performance. Use [the recovery worksheet](incident.md).
