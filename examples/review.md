# Release review · S0007

**HOLD** as of 2026-03-08 UTC. The access review conflicts and the release artifact lacks an accepted provenance match. An incident has not been reported in this synthetic case. Neither issue alone proves malicious activity.

[Machine input](release.json) contains only the classified observations. The narrative facts below are fictional reviewer notes supplied alongside the packet. The helper cannot infer them from IDs.

| Ref | Private reviewer note | Judgment and next check |
|---|---|---|
| E0001 | Service lead confirmed scope and accountability. | Supported, medium confidence from one record. Reconfirm if scope changes. |
| E0002 + E0003 | The review certified that removal had taken effect. The later effective-grant export still shows inherited access. | Conflict. High confidence in the discrepancy, low confidence in its cause. Identity should compare group membership and export timestamps before release. Close on a fresh scoped export plus independent approval. |
| E0004 | The artifact digest differs from the one covered by the supplied build record. | Gap, medium confidence. A stale record could explain it. Release Engineering should reconcile source, producer and exact digest before promotion. Close on an independently verified match. |
| E0005 | A prior isolated restore met the agreed objectives in October. | Stale at the example 30-day limit. Continuity should obtain a current isolated test with business acceptance. Present ability remains unknown. |
| E0006 | Alert creation is recorded. Queue delivery and acknowledgement are unverified. | Inconclusive. On-call should provide a dated benign exercise receipt showing both against the approved timing objective. |

**Missing** · Inventory, secrets, baseline, telemetry, response, change and backups. Request the corresponding [evidence](../skills/defense-ledger/references/controls.md) before sign-off. This is a coverage count, not seven observed failures.

**Decision owner** · Proposed release lead. Keep the last approved version in place while evidence is reconciled. Before any later rollout require a change owner, agreed service stop condition and tested safe fallback. If an actual unauthorized grant is suspected, escalate immediately and handle it separately from the release review.

**한국어 요약** · 권한 회수 기록과 실효 권한이 충돌하고 빌드 기록의 해시가 배포 파일과 다릅니다. 두 항목은 배포 전에 해소해야 합니다. 오래된 복구 훈련 기록과 수신 확인이 없는 경보는 현재 정상 작동을 입증하지 못합니다. 나머지 7개 항목은 자료가 없습니다. 실제 무단 권한 부여 정황이 생기면 배포 검토와 별개로 즉시 사고 대응 책임자에게 인계합니다.
