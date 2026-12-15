# Decoys, endpoint signals and recovery approvals

Use this guide for a private staging exercise or an authorized rollout. Nothing starts on skill installation. These examples assume the extracted skill directory. Use `python` on Windows. Keep the canary separate from the recovery copy, the release ZIP, any real secret and any incident original.

## Reserve an HTTP path

```python
from defense_guard import Guard

protected = Guard(app, limit=30, window=10, decoy_paths=["/lab-token"], observe_only=True)
```

Use the same option on `ASGIGuard`. Replace the example with an unused path approved by the application owner. Check actual routing, crawler traffic, accessibility checks and monitoring probes before enabling enforcement. The public example has no secrecy value.

- Match the exact path **as supplied by the server** in WSGI `PATH_INFO` or ASGI HTTP `scope["path"]`. Query parameters, user agents and forwarded headers do not select the route. Case, trailing slashes, mount prefixes and upstream decoding matter. Test the real proxy and framework. Reserve each intended spelling explicitly.
- Supply up to 64 ASCII paths of at most 256 characters. Use slash-separated letters, digits, dots, underscores, hyphens or tildes. Root, empty interior segments, dot segments and escapes are refused.
- A match precedes peer, database, health and in-flight checks. Enforcement returns an empty **404** with `Cache-Control: no-store`. It consumes no quota and never calls the app. Observation increments `would_block` and forwards the request. Neither mode bans subsequent requests. Non-HTTP ASGI scopes pass through.
- Observation mode is read-only after construction. Drain the old worker's batch and create a new wrapper to enforce. Every worker must agree on the path set for a shared database. Use a fresh private database on policy changes. Leave the path option empty for previous routing behavior.

Monitor `defense_ledger_decisions_total{outcome="decoy"}` alongside `defense_ledger_observe_only`. In each worker, have **one** private consumer drain a coalesced batch more frequently than the correlation window. The time is the latest hit. A count may cover earlier hits. The drain clears the batch, preserves cumulative counters and performs no disk or network operations.

```python
import json

batch = protected.pop_decoy_event()
if batch is not None:
    print(json.dumps(batch), flush=True)  # Use only on a private event stream.
```

A crash can lose pending events. Keep independent access records under your retention policy. Check the web server's own logs separately. The guard never exports a request path, client IP or credential.

## Watch a synthetic file

Choose an absent directory inside a trusted, private, local parent. Start the foreground watcher.

```sh
python3 -I scripts/signals.py watch ./new-canary
```

It creates only `new-canary/canary.txt` with an inert marker. It checks metadata roughly once per second without reopening the file for content. Change the marker in a disposable test to see `canary_changed` and exit 3. The watcher leaves the evidence in place. A startup or I/O error emits `canary_stopped` and exits 2. Ctrl+C stops a healthy watcher and leaves the marker. Restart in a new directory. Do not point recovery at this marker.

A changed access timestamp produces `canary_access_hint` only. Some filesystems suppress or delay it. Backup tools and indexers may update it. Changes between polls or writes preserving identity, size and modification time can be missed. A quiet watcher does not establish that no one opened the file.

Use a current patched CPython. New directories request mode 0700. POSIX mode and owner checks stop on drift. Check inherited ACLs and mount policy independently. Windows support for restricted creation depends on the runtime, including [3.10.15](https://docs.python.org/3.10/library/os.html#os.mkdir), [3.11.10](https://docs.python.org/3.11/library/os.html#os.mkdir) and [3.12.4](https://docs.python.org/3.12/library/os.html#os.mkdir) or later patches. Verify Windows DACLs on both directory and file. No continuous Windows ACL audit is installed. Use a dedicated service identity distinct from untrusted users. Processes with read access, administrators and a compromised host remain outside this protection.

## Bring in endpoint evidence

Use an existing authorized collector. Project just the following fields locally. Discard raw logs, accounts, arguments and device identifiers before feeding the correlator. Never feed arbitrary web input or upload native security logs to a chat client. Output is evidence for an investigator. An open notification alone cannot establish data theft.

| Source | Projection into one JSON object | Match |
|---|---|---|
| [Windows Security 4663](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4663) | `event="windows_4663"`, `at`, `path=ObjectName`, `object_type=ObjectType`, `access_mask=AccessMask` as hex text | Successful file audit, exact canary path, File object, ReadData bit 0x1 set. Requires file system auditing and an applicable SACL upstream. |
| [Apple Endpoint Security](https://developer.apple.com/documentation/endpointsecurity/es_event_type_notify_open) | From a NOTIFY_OPEN message use `event="macos_open"`, `at`, `path=event.open.file.path`, `path_truncated=event.open.file.path_truncated` as boolean | Exact untruncated path. This reports an open, with no inference about bytes read. Requires an authorized Endpoint Security client. |

Use integer Unix seconds from the event for `at`. Supply `--canary` when accepting endpoint projections. Match the **same absolute path spelling** as the collector, including drive, case and volume prefix. Compare locally and forward only matching canary events. Do not include extra fields. The CLI accepts these projections. Keep native event log files with the collector. The CLI does not change audit policy, request elevated privileges or identify processes by tool name.

## Correlate one service on one host

Multiplex trusted watcher stdout, HTTP batches and optional projected events into a single UTF-8 JSON Lines stream for **one** deployment and one canary. Keep separate processes per scope. Do not combine unrelated customers or hosts. Put diagnostics on stderr. Use `mirror.py --json` for recovery events. A dedicated collector must preserve event boundaries and supervise process health.

```sh
python3 -I scripts/signals.py correlate --canary /private/staging/new-canary/canary.txt --window 60
```

For a local, synthetic demonstration in any shell, run this Python snippet from the extracted skill directory. It uses no real endpoint logs.

```python
import json, subprocess, sys, time

t = int(time.time())
events = [
    {"event": "http_decoy", "at": t, "count": 1, "blocked": True},
    {"event": "mirror_restored", "at": t},
]
subprocess.run([sys.executable, "-I", "scripts/signals.py", "correlate"],
               input="".join(json.dumps(e) + "\n" for e in events), text=True, check=True)
```

The first event yields **REVIEW**. Two distinct families in the last 60 seconds yield **ESCALATE** for investigation. HTTP decoy hits, file events and verified repairs form three families. Repeated events from one family never corroborate each other. An observed HTTP hit retains `blocked=false`. Access-time hints and stopped monitors always stay at REVIEW and do not contribute to escalation. Ready messages are ignored.

- Inspect traffic legitimacy and independent evidence before containment. Correlation establishes proximity only. No account lock, IP ban, endpoint isolation or external notification follows.
- A stream holds one timestamp per family in memory. It has no persistence or source authentication. Keep the transport private, authenticate senders upstream, synchronize clocks and send fresh events. Replay within the window remains possible.
- Window range is 1–3600 seconds. Malformed, oversized (over 4096 bytes including newline), future or expired records are rejected privately. Processing continues. The CLI exits 2 at EOF if any record was rejected. Out-of-scope projections are ignored. The output contains no path.
- Compare behavior with `scripts/selfcheck.py --json` and verify alert delivery in staging. Roll back by restoring the previous wrapper and its matching database, stopping the watcher and disconnecting the private collector. Preserve evidence before removing anything.

## Require an approved signature for recovery

[Mirror basics and stop conditions](protection.md#6-managed-copy--지정-복사본-자동-복구) apply. The optional signed mode uses [Ed25519 verification](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/). Provide an independently pinned SHA-256 **and** the approved signer's raw 32-byte public key as 64 hex characters. Have the authorized release system sign the exact static file bytes and deliver the detached 64-byte binary signature. Keep the private key off the recovery host.

```sh
# Use an isolated environment and your approved dependency source.
python3 -m pip install --only-binary=:all: cryptography==51.0.1
python3 -I scripts/mirror.py ./trusted/notice.txt ./new-copy \
  --sha256 "$APPROVED_SHA256" --public-key "$APPROVED_PUBLIC_HEX" \
  --signature ./trusted/notice.txt.sig --json
```

A missing package, unpaired arguments, invalid signature or wrong digest prevents publication. Omitting both signature options selects the existing digest-only mode. Enforce the required flags in trusted deployment configuration. A signer authenticates bytes only. Separately bind the intended filename, release, current approved hash and key in the operator's change record. Revoke compromised keys and stop obsolete processes before rolling out a new version. The verifier has no revocation service or automatic version selection.

On each publication the mirror rechecks the pinned digest against the in-memory baseline, then reads back the result. It never adopts a later version of the source. JSON mode emits `mirror_ready`, `mirror_restored` and `mirror_stopped`. Preserve a separate forensic copy when necessary. A successful restore does not prove the host is clean.

## 한국어 운영 기준

미끼 경로는 미사용 경로만 명시적으로 등록합니다. 관찰 모드에서는 요청이 통과합니다. 강제 모드는 일치한 요청만 404로 끝내며 다른 경로는 기존 한도를 따릅니다. 파일 감시는 새 폴더에 만든 가짜 문서의 메타데이터를 확인합니다. 접근 시각만으로 읽기 성공이나 공격을 단정하지 마세요. Windows 4663과 macOS 파일 열림 신호에는 별도로 권한을 받은 수집기가 필요합니다.

동일 서비스·동일 호스트의 자료만 묶으세요. 서로 다른 신호가 겹치면 담당자에게 조사를 요청합니다. 자동으로 계정이나 단말을 차단하지 않습니다. 복구용 SHA-256과 공개키는 별도 승인 경로로 전달하세요. 서명 검증을 의무화하려면 실행 설정에 두 서명 옵션을 고정하고 배포 전 잘못된 서명으로 시작이 거절되는지 확인하세요.
