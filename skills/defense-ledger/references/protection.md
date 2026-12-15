# Application protection · 운영 통합 가이드

The agent reviews evidence. Python middleware enforces request decisions. The separate foreground mirror owns one disposable copy. Installing the skill, passing a drill or receiving a positive assessment **never turns protection on**. Do not deploy code, start a persistent monitor or edit a service during a review. For a live rollout establish authorization, target, decision owner, traffic policy, stop conditions and rollback. Real incident handoff takes priority.

## 1. Prove the installation

Run `python3 -I scripts/selfcheck.py --json` from the installed folder. On Windows use `python`. The check uses synthetic requests, a test clock, a private temporary database and a temporary file. It binds no port. The expected shared sequence is `[200, 200, 429]`. Health recovery is `[200, 429, 503, 503, 200]`. A decoy followed by two normal requests gives `[404, 200, 429]`. The simulated ESCALATE demonstrates correlation in a test. No operational state is read.

## 2. Choose the integration boundary

Copy the reviewed [guard.py](../scripts/guard.py) into your project as `defense_guard.py`. Preserve an unwrapped application binding for rollback. Instantiate one wrapper per app per worker. ASGI non-HTTP scopes, including WebSocket and lifespan, pass through unchanged. Do not expose health administration or metrics through the protected route itself.

```python
from defense_guard import Guard, ASGIGuard

# Choose one. These are staging values.
wsgi_application = Guard(existing_wsgi_app, limit=30, window=10, max_inflight=12, observe_only=True)
asgi_application = ASGIGuard(existing_asgi_app, limit=30, window=10, max_inflight=12,
                             observe_only=True)
```

The policy sees WSGI REMOTE_ADDR or ASGI scope["client"][0]. IPv4-mapped IPv6 is normalized. The module never parses forwarded headers. A reverse proxy can collapse traffic onto one IP, or an upstream server can replace the address before middleware runs. Validate the actual identity path at the server and gateway. Do not trust client-supplied headers. NAT users may share quotas. Use an upstream control for bandwidth, body size and connection exhaustion.

| Argument | Default | Scope and semantics |
|---|---|---|
| limit, window | Required | Positive integer attempts per peer in a fixed interval of seconds. Adjacent windows can admit two bursts. |
| capacity | 4096 | Maximum distinct peers in the current window. Saturation refuses new peers until reset. |
| ready, cooldown | None, 5 | Synchronous local readiness predicate and minimum seconds between recovery samples. Per instance. |
| max_inflight | None | Optional per-instance active HTTP work limit. Omit to preserve the original WSGI response iterable. |
| max_pending | 32 | ASGI only. Maximum outstanding shared quota checks per instance, including queued work. |
| database, key | None, None | Supply both for same-host SQLite quotas. Otherwise memory-only state resets with the worker. |
| observe_only | False | True forwards even would-be denials. It still counts attempts, samples readiness and updates the quota store. |
| decoy_paths | Empty | [Exact reserved paths](signals.md) take precedence and skip quota, readiness and cap checks. Count observation and enforcement separately. |

## 3. Share only the quota

```python
import os
from pathlib import Path
from defense_guard import ASGIGuard

application = ASGIGuard(
    existing_asgi_app, limit=30, window=10, capacity=4096,
    database=Path(os.environ["LEDGER_DB"]),
    key=bytes.fromhex(os.environ["LEDGER_KEY_HEX"]),
    max_inflight=12, max_pending=16, observe_only=True,
)
```

Use a dedicated absolute path in an existing private local directory. Use a high-entropy secret of at least 32 bytes provisioned once from a trusted secret manager. Supply identical bytes to all participating workers. Do not log it, put it in shell history or regenerate it per worker. Never point the module at a business database, shared network drive, synced folder or untrusted path.

A short SQLite `BEGIN IMMEDIATE` transaction serializes rollover, capacity and per-peer accounting. A writer can block another writer. Startup lock timeout is 2 s, request lock timeout is 100 ms. These are SQLite busy timeouts, not end-to-end deadlines. Benchmark representative contention locally. ASGI offloads SQLite work to the default executor. Cancellation retains the slot until the worker finishes. An already submitted check may consume quota after disconnect.

- Matching workers share **only** window start, table capacity and peer counts. Readiness, in-flight caps, executor slots and metrics stay local. A multi-host deployment needs a gateway or distributed quota service.
- The store persists a keyed policy identifier and window-scoped HMAC-SHA256 tokens over normalized peer addresses. No raw IP or key is written by this module. Tokens remain sensitive pseudonyms. Old rows are logically cleared on the first request after expiry. There is no guaranteed physical erasure.
- The shared clock uses wall time across restarts. A clock before the recorded start fails closed. Forward jumps can reset the window early. Local memory uses monotonic time.
- Mismatched key, limit, window, capacity, decoy path set or observation mode fails construction. Plan a coordinated cutover to a new private path for policy or key changes. Do not mix shadow and enforced traffic in one file. A new file starts a fresh budget.
- On a missing live file, busy timeout or SQLite error, enforcement returns 503. Never fall back to independent counters silently. On a **fresh startup** an absent file is initialized. Investigate unexpected resets before restarting.

## 4. Understand the lifecycle

Admission order is exact decoy matching, storage backpressure for shared ASGI, peer validation, quota reservation, readiness and finally the active-work cap. The first rejection wins. An attempt can consume quota even if the app is unhealthy or busy. Denials have an empty body and Cache-Control no-store. Only 429 and 503 include Retry-After in seconds. The gate does not read request bodies, retry requests or cancel running operations.

For automatic pause and resume supply `ready=local_readiness`. Only literal True is healthy. Exceptions and stale or non-boolean results must be treated as unhealthy. The callback must check freshness itself. It executes under a lock and can run on the event loop. Never perform I/O, await, call this guard recursively or depend on an endpoint that the same guard blocks. Maintain a trusted, independently refreshed local signal.

| Event | Outcome |
|---|---|
| Failed readiness at t=0 | Pause and require two healthy observations |
| Request before cooldown | 503 without another sample |
| First eligible healthy observation | Stay paused and schedule next check |
| Second consecutive healthy observation after cooldown | Resume and evaluate the active-work limit |
| Another failed sample | Restart the two-observation sequence |

Recovery is request-driven. No process restart or backend repair occurs. For WSGI the slot lasts until iterable exhaustion, error or server close. A compliant server must close abandoned responses. Wrapping an iterable can affect file-wrapper optimizations. For ASGI release follows application return, exception or cancellation. In both protocols an optional in-flight cap should reflect workload duration and service capacity.

## 5. Observe, enforce, roll back

Call `application.snapshot()` for a dictionary or `application.metrics()` for Prometheus text. No listener is opened. Export privately through your monitoring stack, one series set per instance. Never expose internal counters through a public route. In-flight tracking is zero when the cap is disabled. Missing snapshot counters are zero.

| First decision | Enforced response | Investigation |
|---|---|---|
| allowed | App decides | Admission alone says nothing about downstream success |
| decoy | 404 | Check reserved path ownership and private batches from pop_decoy_event() |
| limited | 429 | Check peer normalization and burst distribution |
| busy | 503 | Check work duration, streaming clients and worker capacity |
| unready | 503 | Check signal freshness, check_errors and resumed |
| capacity | 503 | Review distinct peers, memory and window size |
| invalid_peer | 503 | Verify server-provided peer identity |
| store_error | 503 | Check path, locking, clock and store health privately |
| overloaded | 503 | Inspect pending SQLite work and executor contention |

Start in observation with an agreed legitimate-traffic sample. Validate would_block, false positives, service errors and latency against approved limits. Observation still forwards requests. Avoid using it as protection. Test failure and recovery in staging. Canary an enforcing instance with a separate store. If a stop condition is reached, restore the previous binding and verify service health and effective routing. Keep upstream controls in place.

**한국어 운영 요약** · 관찰 모드에서는 차단 대상 요청까지 통과합니다. 프록시 뒤에서는 서버가 전달하는 실제 주소를 먼저 확인하세요. 같은 호스트에서만 SQLite 파일과 키를 공유하고, 운영과 관찰은 서로 다른 파일을 사용하세요. 요청 한도만 공유됩니다. 동시 처리량과 상태 확인, 지표는 워커별입니다. 차단 모드에서 저장소 오류가 나면 503을 반환합니다. 오차단·지연이 사전에 정한 기준을 넘으면 기존 앱 진입점으로 복귀하고 상태를 재확인하세요.

## 6. Managed copy · 지정 복사본 자동 복구

For a second trust check and private event export see [signed recovery and local signals](signals.md). Keep the managed file separate from any canary or forensic original.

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

[Python WSGI](https://peps.python.org/pep-3333/) · [HTTP 429](https://www.rfc-editor.org/rfc/rfc6585.html#section-4) · [HTTP 503](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.4) · [Circuit breaker design](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker) · [ASGI HTTP](https://asgi.readthedocs.io/en/latest/specs/www.html) · [SQLite transactions](https://www.sqlite.org/lang_transaction.html) · [Prometheus text](https://prometheus.io/docs/instrumenting/exposition_formats/)
