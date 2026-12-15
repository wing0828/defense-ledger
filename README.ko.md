<img align="right" src="skills/defense-ledger/assets/rabbit.jpg" width="164" alt="노트북을 든 Defense Ledger 토끼">

# Defense Ledger — AI 사이버 보안·방어 스킬

[![CI](https://github.com/wing0828/defense-ledger/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/wing0828/defense-ledger/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/wing0828/defense-ledger)](https://github.com/wing0828/defense-ledger/releases/latest)
[![MIT](https://img.shields.io/badge/license-MIT-167d62)](LICENSE)

**Claude Code, Codex, Grok Build, Antigravity에서 보안 증거를 검토하고 침해 사고 대응을 훈련하세요.** 함께 제공하는 Python 미들웨어는 Flask(WSGI)와 FastAPI(ASGI)에서 미끼 경로와 초과 요청을 차단합니다. 별도의 감시 도구는 검증된 정적 파일 사본을 자동 복구합니다.

[English](README.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [설치용 ZIP](https://github.com/wing0828/defense-ledger/releases/latest) · [운영 가이드](skills/defense-ledger/references/protection.md) · [보안 제보](SECURITY.md)

## 스킬 설치

Node.js 22.20 이상이 있는 프로젝트에서 [Skills CLI](https://github.com/vercel-labs/skills)로 설치합니다. 소스를 검토하고 안내에 따라 사용할 도구를 선택하세요.

```sh
npx skills add wing0828/defense-ledger --skill defense-ledger
```

설치 전에 목록만 보려면 `npx skills add wing0828/defense-ledger --list`를 실행하세요. 버전을 고정하려면 [v1.4.0 ZIP](https://github.com/wing0828/defense-ledger/releases/download/v1.4.0/defense-ledger-v1.4.0.zip)을 받고 [체크섬](https://github.com/wing0828/defense-ledger/releases/tag/v1.4.0)을 확인하세요.

**설치만으로 운영 서비스가 바뀌지는 않습니다.** [로컬 데모](#로컬에서-동작-확인하기)에서 동작을 확인한 뒤 [앱에 연결](#앱에-연결하기)하세요.

## AI 도구별 설치와 호출

**수동 설치**는 압축을 푼 `defense-ledger` 폴더 또는 소스의 [skills/defense-ledger](skills/defense-ledger/) 폴더 전체를 프로젝트 루트 기준으로 아래 경로 한 곳에 넣고 새 세션을 여세요. Claude Code라면 `.claude/skills/defense-ledger/SKILL.md`가 되어야 합니다. 기존 설치본을 교체하기 전에는 직접 수정한 파일을 보관하세요.

| 도구 · 공식 문서 | 폴더를 넣을 위치 | 호출 또는 업로드 |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `/defense-ledger` |
| [Claude · Web](https://support.claude.com/en/articles/12512180-use-skills-in-claude) | 웹 업로드 | Plugins → Add → Upload plugin |
| [Grok Build · Terminal](https://docs.grok.com/build/features/skills-plugins-marketplaces) | `.grok/skills/` | `/defense-ledger` |
| [Grok Build · Agents Window](https://docs.grok.com/build/agents-window/skills) | `.agents/skills/` | `/defense-ledger` |
| [Google Antigravity](https://antigravity.google/docs/skills/) | `.agents/skills/` | `/defense-ledger` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.gemini/skills/` | `/skills list`에서 확인 후 이름으로 요청 |
| [GitHub Copilot](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) | `.github/skills/` | Copilot에 `defense-ledger` 사용 요청 |
| [Cursor](https://cursor.com/docs/context/skills) | `.cursor/skills/` | 스킬 목록에서 `defense-ledger` 선택 |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/` | `$defense-ledger` |
| [ChatGPT · Web](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) | 웹 업로드 | 사용 가능한 경우 Skills → Add → Upload |

**웹**에서는 조직 정책과 메뉴를 확인하세요. Claude는 설치 ZIP을 그대로 업로드하고 활성화합니다. 구형 화면에서는 Customize → Skills에서 업로드할 수 있습니다. ChatGPT는 Skills 업로드가 허용된 경우 화면에서 요구하는 파일 형식을 따르세요. 아이콘과 스크립트 실행 지원은 클라이언트마다 다릅니다.

### 일반 Grok 채팅 등 설치 메뉴가 없는 환경

[SKILL.md](skills/defense-ledger/SKILL.md)와 필요한 문서만 첨부하거나 내용을 붙여 넣으세요. 배포 판단은 [controls.md](skills/defense-ledger/references/controls.md), 사고 인계는 [incident.md](skills/defense-ledger/references/incident.md)를 사용합니다. 아래 예시는 모든 도구에서 비식별 자료로 시도할 수 있습니다.

```text
Defense Ledger 지침으로 다음 가상 상황을 검토해 줘.
권한 회수 티켓은 완료됐지만 최신 실효 권한 보고서에는 역할이 남아 있어.
증거 충돌, 미확인 사실, 담당자별 재검증 기준을 구분해 줘.
외부 전송, 실제 설정 변경, 실행하지 않은 검사 결과 추정은 하지 마.
```

**확인 기준**은 권한 회수가 끝났다고 단정하지 않고 상속 권한과 보고서 시각의 대조를 요청하는 것입니다. 문서만 제공한 채팅은 설명과 판단을 지원합니다. 실제 웹 차단은 앱에 연결해야 하며 파일 복구에는 로컬 실행이 필요합니다. 표는 공식 문서 기준이며 모든 클라이언트에서 직접 실행 검증한 것은 아닙니다.

## 로컬에서 동작 확인하기

![모의 검사에서 미끼 요청은 404, 정상 요청은 200, 한도 초과 요청은 429를 반환합니다. 변경된 일회용 사본은 원래 내용으로 복구됩니다.](docs/selfcheck.gif)

macOS · Linux · Windows에서 Python 3.10 이상을 사용합니다. 핵심 기능은 표준 라이브러리만 사용합니다.

```sh
git clone https://github.com/wing0828/defense-ledger.git
cd defense-ledger
python3 -I skills/defense-ledger/scripts/selfcheck.py
```

Windows에서는 `python3` 대신 `python`을 사용하세요. 설치용 ZIP을 받았다면 압축을 푼 `defense-ledger` 폴더에서 `python3 -I scripts/selfcheck.py`를 실행합니다.

```text
PASS recovery: 200 -> 429 -> 503 -> 503 -> 200
PASS WSGI + ASGI: 200 -> 200 -> 429
PASS observe-only: forwarded=2 would_block=1
PASS decoy: 404 -> 200 -> 429
PASS synthetic HTTP + recovery: ESCALATE
PASS temporary copy restored. No live controls installed.
```

`--json`을 붙이면 동일한 결과를 CI에서 파싱할 수 있습니다. 자체 점검은 가상 요청과 임시 파일만 사용합니다. **앱에 미들웨어를 연결하거나 감시 도구를 실행해야 실제 보호가 시작됩니다.**

## 미끼 경로를 차단하면 정상 요청도 막힐까?

자체 점검은 동일한 접속 주소에 정상 요청 한 건을 허용합니다. 미끼 요청은 404로 끝나고 한도는 그대로 남습니다. 다음 정상 요청은 200, 한도를 초과한 요청은 429입니다. 마지막 `ESCALATE`는 서로 다른 모의 경보를 묶은 훈련 결과입니다.

```python
from defense_guard import Guard  # scripts/guard.py를 defense_guard.py로 복사

protected = Guard(app, limit=30, window=10,
                  decoy_paths=["/lab-token"], observe_only=True)
# 워커별 수집기 하나가 요청 처리 경로 밖에서 주기적으로 호출
batch = protected.pop_decoy_event()
```

실제 서비스에서는 사용하지 않는 경로를 지정하세요. 먼저 관찰 모드에서 프록시의 경로 변환, 정상 크롤러와 점검 트래픽을 확인합니다. `observe_only=False`로 전환하면 경로가 정확히 일치할 때 DB와 앱 호출 전에 빈 404를 반환합니다. 공유 DB를 쓰는 워커는 모두 같은 경로 목록을 사용하고, 정책 변경 시 새 전용 DB로 전환합니다.

| 신호 | 확인할 수 있는 사실 |
|---|---|
| 웹 미끼 | `blocked`로 실제 차단과 관찰을 구분합니다. 횟수와 마지막 접촉 시각을 모으며 IP·경로·헤더는 내보내지 않습니다. |
| 미끼 파일 | `signals.py watch`가 새로 만든 문서의 메타데이터 변화를 확인합니다. 접근 시각은 보조 신호입니다. |
| 단말 감사 기록 | 승인된 수집기에서 Windows 4663 또는 macOS NOTIFY_OPEN 기록 중 지정한 파일에 해당하는 항목을 연결합니다. |
| 자동 복구 | 별도 승인된 SHA-256을 확인합니다. 선택 기능인 Ed25519 서명 검증에는 `cryptography` 패키지가 필요합니다. |

[경보·서명 운영 가이드](skills/defense-ledger/references/signals.md)에 실행 예제, 수집 필드, 종료 코드가 있습니다. 한 서비스와 한 호스트의 신호만 묶으세요. 기본 60초 안에 다른 종류의 신호 두 개가 겹치면 조사를 요청합니다. 파일 읽기 권한이 있는 로컬 프로세스는 계속 파일을 읽을 수 있습니다. REA·Ghidra 같은 도구 이름만으로 공격을 판단하지 않습니다.

## 워커가 4개인데 요청 한도가 왜 4배일까?

한 IP에 10초당 30건을 허용한다고 가정합니다. 프로세스마다 별도 메모리에서 세면 요청이 고르게 분산될 때 최대 120건까지 통과합니다. 같은 서버의 워커들이 SQLite 파일과 키를 공유하면 하나의 트랜잭션에서 한도를 확인하고 사용량을 갱신합니다.

```mermaid
flowchart LR
    W[WSGI] --> D{미끼 경로 일치}
    A[ASGI HTTP] --> D
    D -->|예| N[404]
    D -->|아니요| IP[접속 주소 확인]
    IP --> Q{할당량}
    Q -->|초과| R[429]
    Q -->|확보| H{상태 정상 및 슬롯 여유}
    H -->|아니요| S[503]
    H -->|예| APP[앱 호출]
    APP --> END[종료 시 슬롯 반환]
```

위 그림은 차단 모드의 주요 경로입니다. 관찰 모드에서는 거절 대상도 앱으로 보냅니다. [전체 응답 조건](skills/defense-ledger/references/protection.md)을 확인하세요.

## 앱에 연결하기

[guard.py](skills/defense-ledger/scripts/guard.py)를 검토하고 웹 프로젝트에 `defense_guard.py`로 복사합니다. 다음은 기존 Flask 앱과 FastAPI 앱에 각각 적용하는 예입니다. 먼저 관찰 모드에서 정상 트래픽의 오차단 가능성을 확인하세요.

```python
from defense_guard import ASGIGuard, Guard

# Flask의 라우트와 확장 모듈은 그대로 두고 WSGI 호출부만 감싼다.
flask_app.wsgi_app = Guard(
    flask_app.wsgi_app, limit=30, window=10, max_inflight=12, observe_only=True
)

# ASGI 서버의 진입점을 application으로 설정한다.
application = ASGIGuard(
    api, limit=30, window=10, max_inflight=12, observe_only=True
)
```

위 코드는 각각 메모리에 집계합니다. 같은 호스트에서 한도를 공유하려면 두 생성자에 아래 `**shared`를 전달합니다. 전용 로컬 DB의 절대 경로와 32바이트 이상의 무작위 키를 사전에 준비하세요. 모든 참여 워커에 같은 키를 비밀 관리 시스템으로 주입합니다.

```python
import os

shared = {
    "database": os.environ["LEDGER_DB"],
    "key": bytes.fromhex(os.environ["LEDGER_KEY_HEX"]),
}
application = ASGIGuard(api, limit=30, window=10, max_inflight=12,
                        observe_only=True, **shared)
```

**배포 순서**

1. 프록시 뒤에서 앱이 읽는 주소를 확인합니다. WSGI는 `REMOTE_ADDR`, ASGI는 `scope["client"][0]`을 사용합니다. 미들웨어가 전달 헤더를 직접 해석하지 않습니다.
2. `observe_only=True`에서 정상 요청의 예상 차단 건수와 지연을 측정합니다. 이 단계에서는 저장소 오류가 있어도 요청이 통과합니다.
3. 기존 경보를 수집한 뒤 소수 인스턴스부터 `observe_only=False`와 별도 DB로 새 미들웨어를 생성합니다. 실행 중인 인스턴스의 모드는 읽기 전용입니다. 관찰 모드와 강제 차단 모드에서 같은 DB를 사용하면 초기화가 거부됩니다.
4. 정상 트래픽 차단률이나 지연이 사전에 정한 한계를 넘으면 기존 앱 진입점으로 되돌립니다. 복귀 후 정상 요청과 상태 신호를 다시 확인합니다.

## 언제 차단하고 언제 풀리는가?

| 신호 | 강제 모드 | 재개 조건 |
|---|---|---|
| 등록한 미끼 경로 | 404 | 해당 경로만 거절하며 정상 경로는 즉시 별도 평가 |
| IP별 요청 한도 소진 | 429 | 다음 고정 시간 구간 |
| `max_inflight` 소진 | 503 | 진행 중인 요청이 끝나 슬롯 반환 |
| `ready()` 실패 | 503 | `cooldown` 간격으로 두 번 연속 정상 |
| 공유 DB 잠금 시간 초과·누락 | 503 | 저장소가 정상화되고 다음 예약 성공 |
| ASGI 대기열 포화 | 503 | 대기 중인 DB 작업 종료 |
| 접속 주소 누락·오류 | 503 | 서버의 주소 전달 설정 정상화 |

모든 차단 응답에 `Cache-Control: no-store`를 넣고, 429와 503에만 `Retry-After`를 포함합니다. 요청 본문을 읽거나 결제 같은 작업을 자동 재시도하지 않습니다.

- **상태 기반 재개**를 쓰려면 `ready=local_readiness, cooldown=5`를 추가합니다. 독립적으로 갱신한 로컬 신호의 유효기간을 확인한 뒤 정확히 True를 반환하는 동기 함수여야 합니다. 함수 안에서 네트워크를 호출하지 마세요. 재개 판정은 다음 요청이 들어올 때 수행합니다.
- **할당량만 공유합니다.** 동시 처리량, 상태 판단, 지표는 워커별입니다. WSGI는 스트림이 닫힐 때, ASGI는 앱이 반환하거나 취소될 때 슬롯을 반환합니다. WebSocket과 lifespan은 그대로 통과합니다.
- **운영 한계**가 있습니다. 고정 구간 경계에서는 짧은 시간에 두 구간의 요청이 몰릴 수 있습니다. SQLite는 로컬 단일 호스트용입니다. 여러 서버의 공통 한도와 회선 보호는 앞단 게이트웨이에서 처리하세요.

## 관측과 재현

```python
print(application.snapshot())  # 현재 워커의 카운터와 상태
print(application.metrics())   # Prometheus 텍스트 포맷
```

IP, URL, 사용자 식별자는 지표에 포함하지 않습니다. 수집용 HTTP 엔드포인트는 자동으로 열리지 않습니다. 아래는 관찰 전용 작업의 최근 5분간 예상 차단 비율입니다. 요청이 없으면 비율은 의미가 없습니다.

```promql
sum(rate(defense_ledger_would_block_total{job="ledger-shadow"}[5m]))
/
sum(rate(defense_ledger_decisions_total{job="ledger-shadow"}[5m]))
```

저장소 루트에서 핵심 테스트를 실행합니다.

```sh
python3 -I -m unittest discover -s tests -v
```

[동시성 테스트](tests/test_shared.py)는 독립 프로세스 4개가 한도 7건을 공유하며 40건을 요청했을 때 앱에 정확히 7건이 도달하는지 검증합니다. 처리량 벤치마크와는 별도의 정확성 검사입니다.

선택 사항인 [프레임워크 통합 검사](examples/framework_check.py)는 별도 Python 3.12 가상 환경에서 실행하세요. 로컬 앱 두 개와 Prometheus 파서를 사용합니다.

```sh
python3 -m pip install flask==3.1.3 fastapi==0.168.1 httpx==0.29.0 prometheus-client==0.26.0
python3 -I examples/framework_check.py
```

```text
Flask 200 -> decoy 404 -> FastAPI 200 -> FastAPI 429 | app calls=2 | limited=1
```

## 파일 복구와 모의 사고 훈련

- [파일 복구](skills/defense-ledger/references/protection.md) · 사전 승인된 SHA-256으로 정적 파일 하나를 확인한 후 새 전용 폴더에 복사합니다. 실행 중 약 1초마다 복사본을 확인해 최대 세 번 복구합니다. 네 번째 변경은 조사 대상으로 남기고 중단합니다. 원본 문서, 실행 파일, 사고 증거에는 사용하지 마세요.
- [모의 훈련](skills/defense-ledger/references/drill.md) · `identity`, `ransomware`, `supply-chain`, `agent`, `false-alarm` 중 하나를 선택합니다. 세 번의 의사결정 후 권장 대응과 중대 오류를 확인합니다.
- [증거 검토](skills/defense-ledger/references/contract.md) · [12개 통제 항목](skills/defense-ledger/references/controls.md)별로 실제 결함, 증거 충돌, 유효기간 경과, 미제출을 구분합니다.

```powershell
python -I skills/defense-ledger/scripts/drill.py ransomware --lang ko
Get-Content -Raw examples/release.json | python -I skills/defense-ledger/scripts/assess.py --as-of 2026-03-08 --days 30
```

[합성 예제](examples/review.md)는 의도적으로 **HOLD, 종료 코드 3**을 반환합니다. 4는 사고 인계, 1은 추가 검토, 2는 잘못된 입력, 0은 사람의 검토 준비가 됐다는 의미입니다. 0을 자동 배포 승인으로 연결하지 마세요.

## 배포 ZIP 검증

동일한 릴리스 태그의 신뢰할 수 있는 소스에서 아래 명령으로 배포 ZIP을 바이트 단위로 재검증할 수 있습니다. 체크섬만으로 게시자 신원을 보장하지는 않습니다.

```sh
python3 -I tools/package.py --verify /path/to/defense-ledger-v1.4.0.zip
```

[후보 77개와 선정 근거](docs/survey.md) · [조사 저장소 27개](docs/inventory.md) · [사고 인계](skills/defense-ledger/references/incident.md) · [평가 시나리오](docs/evaluation.md) · [공유용 이미지](docs/social-preview.png) · [MIT](LICENSE)
