<img align="right" src="skills/defense-ledger/assets/rabbit.jpg" width="164" alt="Defense Ledger rabbit with a laptop">

# Defense Ledger — AI Cybersecurity & Defense Skill

[![CI](https://github.com/wing0828/defense-ledger/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/wing0828/defense-ledger/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/wing0828/defense-ledger)](https://github.com/wing0828/defense-ledger/releases/latest)
[![MIT](https://img.shields.io/badge/license-MIT-167d62)](LICENSE)

**Review security evidence and run incident response drills in Claude Code, Codex, Grok Build and Antigravity.** The included Python middleware adds HTTP decoys and rate limiting to Flask (WSGI) and FastAPI (ASGI). A separate monitor restores a verified static copy.

[한국어](README.ko.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [Download ZIP](https://github.com/wing0828/defense-ledger/releases/latest) · [Operations](skills/defense-ledger/references/protection.md) · [Security](SECURITY.md)

## Install the skill

Run this in your project with [Skills CLI](https://github.com/vercel-labs/skills) and Node.js 22.20 or later. Review the source and select your agent when prompted.

```sh
npx skills add wing0828/defense-ledger --skill defense-ledger
```

To inspect the available skill first, run `npx skills add wing0828/defense-ledger --list`. For a fixed version, use the [v1.4.0 ZIP](https://github.com/wing0828/defense-ledger/releases/download/v1.4.0/defense-ledger-v1.4.0.zip) and [checksums](https://github.com/wing0828/defense-ledger/releases/tag/v1.4.0).

**Installation does not enable live protection.** [Run the local demo](#run-the-contract) or [integrate the middleware](#one-quota-across-two-protocols). The helpers use Python 3.10+ on macOS, Windows and Linux. Only optional Ed25519 verification requires `cryptography`.

## Choose your AI host

For manual installation, place the **whole extracted folder** or [skills/defense-ledger](skills/defense-ledger/) under one project-relative parent below. Claude Code should see `.claude/skills/defense-ledger/SKILL.md`. Keep supporting files together, preserve local edits and open a new session.

| Host · official docs | Parent directory | Invoke or upload |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `/defense-ledger` |
| [Claude · Web](https://support.claude.com/en/articles/12512180-use-skills-in-claude) | Web upload | Plugins → Add → Upload plugin |
| [Grok Build · Terminal](https://docs.grok.com/build/features/skills-plugins-marketplaces) | `.grok/skills/` | `/defense-ledger` |
| [Grok Build · Agents Window](https://docs.grok.com/build/agents-window/skills) | `.agents/skills/` | `/defense-ledger` |
| [Google Antigravity](https://antigravity.google/docs/skills/) | `.agents/skills/` | `/defense-ledger` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.gemini/skills/` | Check `/skills list`, then ask by name |
| [GitHub Copilot](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) | `.github/skills/` | Ask Copilot to use `defense-ledger` |
| [Cursor](https://cursor.com/docs/context/skills) | `.cursor/skills/` | Select `defense-ledger` from the skills menu |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/` | `$defense-ledger` |
| [ChatGPT · Web](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) | Web upload | Skills → Add → Upload, if enabled |

On Claude web, upload the intact skill ZIP and enable it. Older layouts may show Customize → Skills. For ChatGPT, follow the upload screen's format if your workspace enables Skills. Icons and script execution depend on the host. The table reflects vendor documentation, not end-to-end certification on every client.

### Plain Grok chat and other hosts without skill installation

Attach or paste [SKILL.md](skills/defense-ledger/SKILL.md) and only the needed reference, such as [controls.md](skills/defense-ledger/references/controls.md) for releases or [incident.md](skills/defense-ledger/references/incident.md) for handoffs. Try this synthetic case on any host.

```text
Use Defense Ledger to review this fictional case. An access removal ticket
is closed but the latest effective grant report still shows the role.
Separate conflicting evidence, unknowns and owner-specific retests.
Do not send data, change systems or claim checks you did not run.
```

Look for a request to reconcile inherited rights and timestamps before closure. Chat instructions alone provide analysis. Request blocking requires application integration, and copy recovery requires a running local monitor.

## Run the contract

![Local self-check. A decoy returns 404, a normal request gets 200, the next gets 429, and the disposable file is restored.](docs/selfcheck.gif)

```sh
git clone https://github.com/wing0828/defense-ledger.git
cd defense-ledger
python3 -I skills/defense-ledger/scripts/selfcheck.py
```

```text
PASS recovery: 200 -> 429 -> 503 -> 503 -> 200
PASS WSGI + ASGI: 200 -> 200 -> 429
PASS observe-only: forwarded=2 would_block=1
PASS decoy: 404 -> 200 -> 429
PASS synthetic HTTP + recovery: ESCALATE
PASS temporary copy restored. No live controls installed.
```

Use `python` on Windows. From an installed skill folder run `python3 -I scripts/selfcheck.py`. Add `--json` for CI. The check uses synthetic requests, controlled time and disposable files. It opens no listener.

## Reserve a path before routing

In the self-check, the first request targets a reserved path. The next two use the same peer and a one-request budget. One reaches the app. The last receives 429. The **synthetic** ESCALATE demonstrates how two different signals trigger investigation.

```python
from defense_guard import Guard  # Copy scripts/guard.py as defense_guard.py

protected = Guard(app, limit=30, window=10,
                  decoy_paths=["/lab-token"], observe_only=True)
# Poll from one private consumer per worker, outside the request handler.
batch = protected.pop_decoy_event()
```

Reserve an unused path. Start in observation. Verify proxy decoding, legitimate crawlers and false positives. With `observe_only=False`, a match returns an empty 404 before any database or app call. Subsequent ordinary requests retain their budget. A worker holds only the count and latest timestamp until drained. Shared deployments need identical path sets and a new private database when changing policy.

| Signal | What it establishes |
|---|---|
| HTTP batch | `blocked` distinguishes enforcement from observation. No peer identifier, path or request headers. |
| File canary | A foreground watcher detects metadata changes on its own synthetic marker. An access timestamp is only a hint. |
| Endpoint collector | Project authorized Windows 4663 or macOS NOTIFY_OPEN events for one exact canary file. |
| Recovery | Require an independently approved SHA-256 and optionally an Ed25519 signature over the source bytes. |

The [operations guide](skills/defense-ledger/references/signals.md) includes a runnable correlation example, the event fields, stop conditions and signature checks. Keep one service and host per stream. Two distinct signal families within the default 60 seconds request investigation. The software does not block local analysis tools or prevent a process with read access from reading a file.

## One quota across two protocols

A Flask worker and a FastAPI worker handle the same client. Each worker can count perfectly and still double the intended limit. Give both the same local SQLite file, policy and secret to serialize quota reservations across processes on one host.

```mermaid
flowchart LR
    W[WSGI] --> D{Reserved path?}
    A[ASGI HTTP] --> D
    D -->|yes| N[404]
    D -->|no| P[Peer identity]
    P --> Q{Quota}
    Q -->|exhausted| R[429]
    Q -->|reserved| H{Ready and slot free?}
    H -->|no| U[503]
    H -->|yes| B[Application]
    B --> C[Release slot on completion]
```

The diagram shows enforcement. Observation forwards would-be denials to the application. [All failure modes and rollback](skills/defense-ledger/references/protection.md#5-observe-enforce-roll-back).

Copy [guard.py](skills/defense-ledger/scripts/guard.py) into your application as `defense_guard.py`. Start in observation. These limits are examples for staging.

```python
from defense_guard import ASGIGuard, Guard

# Flask. Keep the original Flask object and wrap the WSGI callable.
flask_app.wsgi_app = Guard(
    flask_app.wsgi_app, limit=30, window=10, max_inflight=12, observe_only=True
)

# FastAPI. Point the ASGI server at application.
application = ASGIGuard(
    api, limit=30, window=10, max_inflight=12, observe_only=True
)
```

These two minimal examples keep **independent in-memory quotas**. To share, pass the following options to **both** constructors. Provision a private absolute path and the same random key of at least 32 bytes. Never generate a new key per worker.

```python
import os

shared = {
    "database": os.environ["LEDGER_DB"],
    "key": bytes.fromhex(os.environ["LEDGER_KEY_HEX"]),
}
# Example replacement for the ASGI binding above.
application = ASGIGuard(api, limit=30, window=10, max_inflight=12,
                        observe_only=True, **shared)
```

Construct a new wrapper with `observe_only=False` after validating false positives and rollback. Mode is read-only on a running wrapper. Use a separate database for enforcement. For automatic pause and resume add a synchronous `ready` callback backed by a fresh local signal. Two consecutive healthy samples separated by `cooldown` seconds reopen admission.

| Boundary | Behavior |
|---|---|
| Identity | Server peer IP, mapped IPv4 normalized. Forwarded headers ignored. Validate proxy behavior before rollout. |
| Quota | Fixed window. Memory by default. Optional same-host SQLite with window-scoped HMAC peer keys. |
| Contention | Store errors return 503 in enforcement. ASGI offloads SQLite with a bounded pending queue. |
| Concurrency | Per-instance `max_inflight`. WSGI holds through stream close. ASGI releases on return, error or cancellation. |
| Transport | Only HTTP. WebSocket and lifespan pass through. No retries of application operations. |

For multiple hosts, upstream bandwidth protection or a shared distributed identity layer, use a gateway. Keep readiness, administration and telemetry independent of the protected route.

## Inspect the decision

```python
print(application.snapshot())  # Instance counters and state
print(application.metrics())   # Prometheus text, no public endpoint
```

Use a private exporter. Counter labels are fixed. No peer IP, URL, header or user identifier appears in the output. The query below estimates the fraction of requests that observation would have blocked across an observation-only job. An empty denominator produces no useful ratio.

```promql
sum(rate(defense_ledger_would_block_total{job="ledger-shadow"}[5m]))
/
sum(rate(defense_ledger_decisions_total{job="ledger-shadow"}[5m]))
```

### Reproduce the integration test

The core suite requires no third-party packages. The optional [framework check](examples/framework_check.py) runs Flask and FastAPI in process and parses the metrics. Use an isolated Python 3.12 environment for the optional dependencies.

```sh
python3 -I -m unittest discover -s tests -v
python3 -m pip install flask==3.1.3 fastapi==0.168.1 httpx==0.29.0 prometheus-client==0.26.0
python3 -I examples/framework_check.py
```

```text
Flask 200 -> decoy 404 -> FastAPI 200 -> FastAPI 429 | app calls=2 | limited=1
```

[Concurrency tests](tests/test_shared.py) also start four independent processes with one seven-request budget. The test requires exactly seven app calls across forty attempts. This is a correctness check, not a throughput benchmark.

## Beyond HTTP

| Component | Entry point | What you can verify |
|---|---|---|
| Managed copy | [mirror.py](skills/defense-ledger/references/protection.md) | Pin one non-sensitive static file, restore a disposable copy up to three times, stop on the fourth change. |
| Tabletop | [drill.py](skills/defense-ledger/references/drill.md) | Five synthetic scenarios, three decisions each. Critical mistakes trigger retraining. |
| Evidence | [assess.py](skills/defense-ledger/references/contract.md) | Twelve controls. Separate missing evidence, stale observations and unresolved conflicts. |
| Handoff | [Incident worksheet](skills/defense-ledger/references/incident.md) | Scope uncertainty and calculate RTO and RPO independently. |

```sh
python3 -I skills/defense-ledger/scripts/drill.py ransomware
python3 -I skills/defense-ledger/scripts/assess.py --as-of 2026-03-08 --days 30 < examples/release.json
```

The [example](examples/review.md) intentionally exits **3** (HOLD). Other outcomes are 4 ESCALATE, 1 REVIEW, 2 invalid and 0 READY_FOR_REVIEW. Exit 0 never authorizes deployment. A drill score is not operational evidence.

## Verify a release

To compare the downloadable archive byte for byte, use a trusted checkout of the **matching tag**. The [builder](tools/package.py) uses an explicit file list, LF normalization and fixed ZIP metadata. A checksum by itself does not authenticate a publisher.

```sh
python3 -I tools/package.py --verify /path/to/defense-ledger-v1.4.0.zip
```

[77-source survey](docs/survey.md) · [Control tests](skills/defense-ledger/references/controls.md) · [Agent evaluations](docs/evaluation.md) · [Share image](docs/social-preview.png) · [MIT](LICENSE)

Design references include [NIST CSF](https://www.nist.gov/cyberframework), [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) and [GitHub secure use](https://docs.github.com/en/actions/reference/security/secure-use). Decision labels are project-specific. No certification is implied.
