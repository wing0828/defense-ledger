# Optional live controls · 실시간 보호

These modules run independently of the assistant. Installation alone changes nothing. Do not start a persistent process, deploy code or alter user files on the strength of a review or drill. For a live rollout confirm service, traffic policy, readiness source, ownership, rollback and authorization. If these are unknown, demonstrate the isolated check and return a scoped plan. A live incident takes precedence over routine rollout.

## Start safely · 자체 점검

From the installed skill folder with Python 3.10+ run `python3 -I scripts/selfcheck.py` on macOS/Linux or `python -I scripts/selfcheck.py` on Windows. The self-check uses synthetic WSGI requests, a test clock and temporary files. Expect `200 -> 429 -> 503 -> 503 -> 200` and a restored sample. No listener or persistent service is installed.

스킬 폴더에서 위 점검을 실행합니다. 웹 요청 한도 초과, 상태 이상, 두 차례 정상 확인 후 재개, 임시 파일 복구를 확인합니다. 실제 차단은 아래 모듈을 앱에 연결한 뒤에만 동작합니다. 운영 적용 전 테스트 환경에서 실제 트래픽 분포와 복구 기준을 확인하세요.

## 1. Application gate · 웹 요청 제어

Copy the reviewed [guard.py](../scripts/guard.py) into a trusted Python WSGI project as `defense_guard.py`. Import it alongside the existing application. Illustrative settings only.

```python
from defense_guard import Guard

# application is the existing WSGI callable.
application = Guard(application, limit=30, window=10, capacity=4096)
```

For automatic pause and resume add `ready=local_readiness, cooldown=5` to the constructor. Supply an existing thread-safe function that returns exactly True for a current, healthy local signal. It runs under a lock. Never do network or disk I/O, call the guard again or depend on a request that the gate itself blocks. Maintain freshness independently. If no function is supplied, only request limiting and automatic window resets are enabled.

- Each process counts requests per normalized server-provided REMOTE_ADDR in a shared fixed window of `window` seconds. Over-limit requests get HTTP 429. At the boundary counters reset automatically. Requests near a boundary can span two allowances. A full peer table fails closed to new peers with HTTP 503 until reset. Missing or invalid addresses get 503. The module ignores forwarded headers.
- On eligible requests, false, non-boolean or failed readiness checks pause application entry with 503. Two successive healthy observations spaced by at least `cooldown` seconds resume admission. Another failure resets the streak. No background probes, process restarts or automatic retries of client operations. Rate limits apply during a pause. A timed-out backend needs its own recovery mechanism.
- Denials include Retry-After and no-store. In-flight operations continue. `application.snapshot()` returns process totals and pause status without addresses. Monitor limited, capacity, invalid_peer, unready, check_errors and resumed. Missing counters are zero. A successful admission is not a successful business operation.
- This is one process, one app and a shared fixed window. Process restarts reset state. NAT and proxies can pool users, and multiple workers have independent quotas. Confirm direct peer identity or trusted server normalization before use. For distributed enforcement use a managed gateway. The module is not a network firewall, malware detector, ASGI wrapper or volumetric DDoS protection.

**Rollout** · Start with a representative test route and compare allowed, denied and downstream success counts. Test healthy traffic, a failed signal and recovery. Keep independent health and administrative paths. Set a local false-block and availability threshold. If crossed, restore the previous application binding via the approved release process and verify service health. Do not expose snapshot data publicly.

**한국어** · 위 예시는 프로세스별로 같은 IP에 고정된 10초 구간당 30건을 허용합니다. 한도를 넘으면 429, 주소가 잘못됐거나 새 주소를 받을 공간이 없으면 503을 반환합니다. 상태 기반 중단을 사용하려면 `ready`에 앱이 독립적으로 갱신하는 신뢰 가능한 로컬 상태 확인 함수를 연결하세요. 실패 시 503으로 중단하고 기본 5초 간격으로 정상 신호가 두 번 확인되면 다음 요청을 허용합니다. 프록시와 다중 프로세스에서는 한도가 의도와 다를 수 있습니다. 오차단이 발생하면 승인된 이전 앱 구성으로 복귀하세요.

## 2. Managed copy · 지정 복사본 자동 복구

Use [mirror.py](../scripts/mirror.py) only for a disposable, non-sensitive static file in an owner-controlled local directory. It creates a **new** directory under an existing trusted parent and owns one file inside it. The source is read once. Supply a SHA-256 from an independently verified release or trusted baseline. Never derive trust from an unverified current file. Example syntax from the installed folder, replacing the sample arguments before use.

```sh
python3 -I scripts/mirror.py /trusted/notice.txt /private/new-copy --sha256 APPROVED_SHA256
```

```powershell
python -I scripts/mirror.py .\trusted\notice.txt .\new-copy --sha256 APPROVED_SHA256
```

The foreground process compares the copy with approved bytes in memory about once per second. It replaces a changed or missing copy via a same-directory temporary file, verifies the result, and prints RESTORED. It never writes to the source. It accepts one nonempty regular file up to 8 MiB, refuses existing destination directories, and stops on unsafe links, I/O failures, directory replacement or a fourth change. Stop with Ctrl+C. The copy remains. Restart with a fresh directory and an approved digest.

**Limits** · Repair overwrites edits to the disposable copy and does not preserve forensic evidence or metadata. Polling leaves a window where other readers may see modified content. Do not serve executable code from it. A privileged or concurrent hostile local writer is outside the trust model. Use private directories with no other writers, no synchronization and no shared mounts. Never use with credentials, databases, system files or incident originals. If changes recur, withdraw the copy from use, preserve evidence separately and escalate. Stopping does not revert consumers to a prior path.

**한국어** · 독립적으로 확인한 SHA-256과 새 전용 폴더가 필요합니다. 원본은 읽기만 하고 복사본의 변경·삭제를 약 1초마다 확인합니다. 승인된 내용을 메모리에서 복구하며 최대 세 번 복구한 후 네 번째 변경에서는 중단합니다. Ctrl+C로 종료하면 복사본은 남습니다. 복사본의 수정 내용은 덮어쓰므로 중요한 파일이나 증거 원본에는 사용하지 마세요. 다른 사용자가 쓸 수 있는 경로, 클라우드 동기화 폴더, 실행 파일, 개인정보, 시스템 파일은 제외하세요. 반복 변경은 보안 담당자에게 인계하세요.

## Protocol references

[Python WSGI](https://peps.python.org/pep-3333/) · [HTTP 429](https://www.rfc-editor.org/rfc/rfc6585.html#section-4) · [HTTP 503](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.4) · [Circuit breaker design](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker)
