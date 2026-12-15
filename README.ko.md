# Defense Ledger · 보안 증거 검토 스킬

[English](README.md) · [스킬 다운로드](https://github.com/wing0828/defense-ledger/releases) · [후보 77개와 선정 근거](docs/survey.md) · [조사 저장소 27개](docs/inventory.md)

**배포를 멈춰야 할 근거가 있는지, 무엇을 더 확인해야 하는지 구분합니다.** 권한 검토, 공급망 보안, 관제, 사고 인계, 복구 훈련을 다룹니다. 비식별 자료를 바탕으로 담당자가 내릴 결정과 재검증 방법을 정리합니다.

> **배포 보류 · S0007** — 권한 회수 승인 기록과 실제 적용 권한이 일치하지 않습니다. 빌드 출처도 확인이 필요합니다. 증거가 없는 7개 항목은 별도로 표시했습니다. 권한 관리팀은 상속된 권한까지 다시 대조하고, 배포팀은 실제 배포 파일을 승인된 소스와 대조해야 합니다.

[합성 예제 입력](examples/release.json)과 [판단 근거](examples/review.md)를 먼저 살펴보세요.

## 실시간 차단과 자동 복구 · macOS / Windows / Linux

[설치용 ZIP](https://github.com/wing0828/defense-ledger/releases/download/v1.2.0/defense-ledger-v1.2.0.zip)을 검토하고 압축을 푼 뒤 `defense-ledger` 폴더에서 아래 명령 중 하나를 실행하세요. Python 3.10 이상을 사용합니다. 소스 저장소에서는 먼저 `skills/defense-ledger`로 이동하세요.

| 환경 | 로컬 자체 점검 |
|---|---|
| Mac · Linux | `python3 -I scripts/selfcheck.py` |
| Windows | `python -I scripts/selfcheck.py` |

두 줄에 PASS가 나오면 가상 요청과 임시 파일로 동작을 확인한 것입니다. **설치나 자체 점검만으로 PC 전체 또는 운영 서비스에 보호가 켜지지 않습니다.**

- **웹/API** — Python WSGI 앱에 연결하면 IP별 한도 초과 요청을 429로 차단하고 다음 구간에 다시 허용합니다. 상태 확인 함수를 연결하면 이상 시 503으로 중단하고 두 번 연속 정상 확인 후 재개합니다.
- **파일** — 별도 실행한 감시 도구가 새 전용 폴더의 복사본 하나를 약 1초마다 확인합니다. 변경·삭제 시 사전 검증된 내용으로 최대 세 번 복구합니다. 원본에는 쓰지 않습니다.

[연결 방법과 중단·복구 조건](skills/defense-ledger/references/protection.md)을 확인하세요. 운영 적용 전 주소 식별, 오차단 기준, 서비스별 복귀 절차를 검증해야 합니다.

## 모의해킹 방어 훈련

설치 후 `$defense-ledger 랜섬웨어 모의 방어 훈련을 한 단계씩 진행해 줘`라고 요청하세요. 또는 설치한 스킬 폴더에서 Python 3.10 이상으로 직접 실행하세요.

```powershell
python -I scripts/drill.py ransomware --lang ko
```

| 시나리오 | 연습할 판단 |
|---|---|
| `identity` | 관리자 권한 탈취 의심과 업무 연속성 |
| `ransomware` | 파일 접근 장애와 안전한 복구 시점 |
| `supply-chain` | 신뢰할 수 없는 빌드와 운영 노출 |
| `agent` | AI 에이전트의 자료 전송 시도 |
| `false-alarm` | 정상 백업 작업과 경보 오탐 구분 |

가상 사건 3단계에서 A/B/C를 선택하면 판단별 해설과 중대 오류가 표시됩니다. Q로 중단할 수 있습니다. [훈련 진행 방법](skills/defense-ledger/references/drill.md)도 참고하세요. 실제 공격이나 차단 명령을 실행하지 않으며 훈련 점수로 운영 환경의 안전성을 판단할 수 없습니다.

## Codex에서 시작하기

1. [릴리스](https://github.com/wing0828/defense-ledger/releases)에서 스킬 ZIP과 체크섬을 받습니다. Windows에서는 `Get-FileHash .\defense-ledger-v1.2.0.zip -Algorithm SHA256` 결과를 체크섬과 대조합니다.
2. 압축을 풀고 내용을 검토한 뒤, 신뢰하는 프로젝트의 `.agents/skills/` 또는 개인용 `~/.agents/skills/` 안에 `defense-ledger` 폴더를 넣습니다. 소스 전체를 받았다면 `skills/defense-ledger/`만 복사합니다. 기존 설치본을 덮어쓰지 마세요.
3. 해당 프로젝트에서 새 대화를 열고 아래처럼 요청합니다. [Codex 설치 경로 안내](https://developers.openai.com/codex/skills/)도 참고하세요.

```text
$defense-ledger 오늘 배포 판단을 한국어로 정리해 줘.
권한 회수는 승인됐지만 최신 실효 권한 보고서에는 해당 역할이 남아 있어.
복구 작업은 성공했고 서비스 정상화 검수 기록은 없어.
이 요약만 사용해 확인된 문제, 미확인 사항, 담당자별 재검증 조건을 구분해 줘.
```

## 상황별 준비 자료

| 상황 | 제공할 최소 자료 | 받을 결과 |
|---|---|---|
| 배포·권한 검토 | 대상 버전, 실제 권한, 변경 승인, 빌드 출처 | 보류 사유와 증거별 반론, 재검증 방법 |
| 사고 의심 | 가명 처리한 경보 요약, 시각, 업무 영향, 수집 공백 | 담당자에게 전달할 비공개 인계안과 확인 순서 |
| 복구 훈련 | 장애 시작, 복구된 거래의 기준 시점, 서비스 검수 완료, 목표치 | 복구 시간과 데이터 손실 허용 범위의 별도 판정 |

[12개 항목별 검증 기준](skills/defense-ledger/references/controls.md)과 [사고 인계·복구 절차](skills/defense-ledger/references/incident.md)를 제공합니다. 사고가 의심되면 자료가 모두 모일 때까지 기다리지 말고 지정된 대응 책임자에게 즉시 알리세요.

## 선택 기능 · 오프라인 판정

일반 대화에는 Python이 필요 없습니다. 아래는 소스 저장소 최상위 폴더에서 Python 3.10 이상으로 실행하는 PowerShell 예제입니다. 추가 패키지 설치는 필요 없습니다.

```powershell
Get-Content -Raw examples/release.json | python -I skills/defense-ledger/scripts/assess.py --as-of 2026-03-08 --days 30
$LASTEXITCODE
```

예제의 예상 결과는 **HOLD, 종료 코드 3**입니다. 30일은 예시에만 사용한 값입니다. 실제 검토에는 조직의 증거 유효기간을 적용하세요.

| 코드 | 판단과 후속 조치 |
|---|---|
| 4 · ESCALATE | 사고 의심 또는 확인. 대응 책임자에게 즉시 인계 |
| 3 · HOLD | 미해결 결함 또는 증거 충돌. 해소 후 재검토 |
| 1 · REVIEW | 자료 부족, 유효기간 경과 또는 사고 상태 미확인 |
| 0 · READY_FOR_REVIEW | 12개 항목에 현재 근거가 있어 사람의 검토 가능 |
| 2 · 입력 오류 | 판정 없음. [입력 규격](skills/defense-ledger/references/contract.md) 확인 |

**사용 범위** · 입력된 진술의 진위나 실제 시스템 상태는 확인하지 않습니다. 종료 코드 0을 자동 배포 승인에 사용하지 마세요. 판정 도구는 로컬에서 실행되지만 AI 서비스의 데이터 처리 방식은 별개입니다. 원본 로그, 인증 정보, 개인정보는 입력하지 마세요.

[평가 시나리오](docs/evaluation.md) · [보안 제보](SECURITY.md) · [MIT 라이선스](LICENSE)
