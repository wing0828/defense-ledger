# Security policy

Use [GitHub private vulnerability reporting](https://github.com/wing0828/defense-ledger/security/advisories/new) for a problem in this skill or its helper. Share the version, expected behavior, actual behavior and a minimal synthetic example. If private reporting is unavailable, request a private contact channel without disclosing details in public. Only the latest release is targeted for fixes.

Never submit real logs, credentials, customer records, production identifiers or third-party incident details. For a live incident use your organization's approved response channel.

## Trust boundaries

- Inspect the skill before enabling it. Prefer a reviewed revision. A checksum from the same release helps detect corruption but cannot prove publisher identity.
- Treat every observation as an assertion. Keep original evidence, ID mapping, approvals and packet history in a separate protected store. The evidence reviewer does not verify signatures or enforce organizational policy.
- Use a trusted interpreter, local input, fixed arguments and an approved AI environment. Model instructions alone cannot enforce isolation. Restrict tools and network access independently.
- Assessment results are advisory. The separate [optional controls](skills/defense-ledger/references/protection.md) can deny requests or overwrite their dedicated disposable copy. Verify the deployment boundary, rollback and access permissions first. Do not use the mirror in shared or adversarial local directories.

## Deployment assumptions

- Use trusted server peer metadata. Review forwarded address normalization at the edge. The guard covers HTTP after the request has reached the Python server.
- Use private host-local storage for shared quotas. Per-window tokens are pseudonymous. Restrict access to the database, its journals and the key. Set a retention policy. Rotation requires coordinated deployment to a fresh path.
- Observation intentionally forwards requests. Enforcing instances deny on shared store errors. Keep monitoring and emergency rollback independent. Treat a stalled readiness callback as a service risk.
- Never run the mirror in an adversarial directory. The file identity checks reduce accidental replacement risk but cannot protect a compromised host. Preserve incident evidence separately.
- For [signed recovery](skills/defense-ledger/references/signals.md) pin the approved version digest and Ed25519 verification key independently of the payload. Require both signature options in deployment policy. This signature covers a single source file. It provides no release signing, rollback history or revocation service.
- Restrict canary directories and collectors to the intended identity. File timestamps can be unreliable. Audit projections must come from a trusted, appropriately scoped endpoint collector. Only route one service and host per stream. Alert correlation does not identify an actor or prevent a local read.
- Rebuild a release with `python -I tools/package.py --verify PATH_TO_ZIP` from the matching trusted source. Compare the digest with the CI logs and the release. These are integrity checks, not a publisher signature.

보안 문제는 위 비공개 신고 경로로 알려 주세요. 실제 운영 자료 대신 가상 예시를 사용하세요. 진행 중인 사고는 소속 조직의 공식 대응 채널로 인계하세요.
