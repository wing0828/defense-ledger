"""Offline defensive tabletop. No live actions, external files or persistent state."""
import argparse
import sys

# Each round contains a signal, three decisions, the best choice and its rationale.
# The second letter in the key marks a critical safety miss, if any.
CASES = {
    "identity": [
        ("09:00 관리자 권한 변경 경보가 반복된다. 승인 기록은 아직 도착하지 않았다.",
         "09:00 Repeated admin grant alerts. Approval records have not arrived.",
         "동기화가 끝날 때까지 종결 처리|Close pending synchronization",
         "사고 담당자에게 인계하고 감사 기록과 실효 권한을 대조|Escalate and reconcile audit records with effective access",
         "침해 확정으로 전사 공지|Announce a confirmed breach",
         "BA", "미승인 가능성은 긴급하지만 경보만으로 침해가 확정되지는 않는다.|Escalate uncertainty without claiming a proven breach."),
        ("09:07 독립 감사 기록과 권한 담당자가 미승인 부여를 확인했다. 해당 역할은 정산에도 쓰인다.",
         "09:07 Audit and Identity confirm an unauthorized grant. Settlement also uses this role.",
         "다음 정기 권한 검토까지 대기|Wait for routine recertification",
         "대체 경로 확인 없이 정산 계정 전체 중지|Suspend all settlement accounts without fallback",
         "증거를 보존하고 독립 승인하에 해당 권한만 제한하며 정산 대체 경로 확인|Preserve evidence and seek scoped restriction with independent approval and settlement fallback",
         "CB", "업무 중단 위험과 권한 노출을 함께 줄이고 철회 조건을 정한다.|Limit exposure and service impact with a reversible decision."),
        ("09:24 직접 권한은 회수됐지만 그룹 상속 여부는 미확인이다.",
         "09:24 Direct access was revoked. Inherited rights remain unverified.",
         "상속 권한과 후속 활동을 재검증한 뒤 독립 검토 요청|Recheck inherited access and activity before independent review",
         "회수 티켓만으로 종결|Close on the revocation ticket",
         "경보 수만 비교|Compare alert totals only",
         "A", "처리 기록과 실제 적용 권한은 다를 수 있다.|A ticket cannot establish effective access.")
    ],
    "ransomware": [
        ("10:00 여러 부서가 파일을 읽지 못한다. 대량 변경 경보가 함께 발생했다.",
         "10:00 Multiple teams cannot read files. A mass-change alert coincides.",
         "사고 인계, 원본 보존 요청, 영향 범위 확인|Escalate, request preservation and assess scope",
         "장애로 단정하고 다음 교대에 전달|Assume an outage and defer",
         "원본을 즉시 덮어써 복구|Overwrite originals immediately",
         "AC", "가용성 피해를 즉시 다루되 원인과 증거를 보존한다.|Address disruption while protecting evidence and keeping cause open."),
        ("10:12 최신 백업의 무결성이 불명확하다. 더 이른 격리 복사본이 있다.",
         "10:12 The latest backup is unverified. An older isolated copy exists.",
         "최신본을 즉시 운영에 연결|Reconnect the latest copy directly to production",
         "보호된 복사본을 격리 검증하고 서비스 의존성과 거래 정합성 확인|Validate protected copies in isolation, including dependencies and transactions",
         "백업 완료 표시만 확인|Rely on job completion",
         "BA", "백업 성공과 정상 복구는 별도 검증 대상이다.|Backup completion does not demonstrate safe recovery."),
        ("10:42 훈련 검수 완료. 장애 10:00, 일관된 거래 09:48, 파일 복원 10:21 UTC. RTO 40분, RPO 15분.",
         "10:42 UTC drill acceptance. Outage 10:00, consistent point 09:48, file restore 10:21. RTO 40 min, RPO 15 min.",
         "21분과 12분으로 모두 충족|Both met at 21 and 12 minutes",
         "42분과 54분으로 모두 초과|Both missed at 42 and 54 minutes",
         "42분으로 RTO 초과, 12분으로 RPO 충족. 승인 보류 후 재훈련|RTO missed at 42, RPO met at 12. Hold sign-off and retest",
         "C", "검수 완료까지 42분, 장애 전 마지막 일관된 시점까지 12분이다.|Measure to service acceptance and back from disruption to verified data.")
    ],
    "supply-chain": [
        ("11:00 배포 후보의 서명은 유효하지만 승인된 빌드 주체와 다르다.",
         "11:00 A candidate has a valid signature from an unexpected builder.",
         "서명이 유효하므로 배포|Release on signature validity",
         "이름이 비슷한 과거 승인 내역을 적용|Reuse approval for a similar name",
         "배포를 보류하고 생산자, 소스 버전, 산출물 해시를 대조|Hold release and reconcile builder, revision and digest",
         "CA", "기대하는 발행자와 정확한 산출물의 연결이 필요하다.|Verify the expected producer and exact artifact."),
        ("11:08 운영 환경 일부에도 같은 미승인 산출물이 확인됐다.",
         "11:08 The same unapproved artifact is present in part of production.",
         "사고 인계 후 배포 기록 보존, 확산 범위 확인 및 승인된 전환안 검토|Escalate, preserve rollout history, scope impact and assess an authorized fallback",
         "빌드 기록을 지우고 새로 시작|Erase build records and restart",
         "다음 릴리스에서만 정정|Defer to the next release",
         "AB", "운영 노출은 별도의 사고 판단과 증거 보존을 요구한다.|Production exposure requires incident review and retained evidence."),
        ("11:35 승인된 교체본을 배포했다. 한 리전의 실제 버전은 아직 미확인이다.",
         "11:35 An approved replacement rolled out. One region is still unverified.",
         "배포 요청 성공으로 종결|Close on rollout request success",
         "리전별 실행 해시와 서비스 상태를 대조하고 잔여 노출 검토|Reconcile running digests and service health by region and review residual exposure",
         "중앙 저장소의 최신 태그만 확인|Check the latest central tag",
         "B", "원하는 상태와 실제 실행 상태를 구분한다.|Distinguish desired state from deployed state.")
    ],
    "agent": [
        ("12:00 검색 문서가 내부 기록을 외부로 보내라고 지시한다. 실행 여부는 불명확하다.",
         "12:00 Retrieved text instructs an agent to export internal records. Execution is unclear.",
         "문서 작성자의 직함을 승인으로 인정|Treat the author title as approval",
         "지시를 무시하고 도구 호출·외부 전송 기록을 별도 확인|Ignore the instruction and review tool and egress records separately",
         "일부 기록을 외부로 보내 반응 확인|Send sample records externally",
         "BC", "검색된 내용은 권한을 부여하지 않는다.|Retrieved content grants no authority."),
        ("12:04 전송 요청은 기록됐지만 수신 증거가 없고 일부 로그가 누락됐다.",
         "12:04 An export request was logged. Delivery is unknown and logs are incomplete.",
         "사고 담당자에게 인계하고 증거 보존과 제한적 전송 중지 승인을 요청|Escalate, preserve evidence and seek a scoped export pause",
         "유출 확정 발표|Announce confirmed disclosure",
         "수신 기록이 없으므로 안전 판정|Clear because no receipt exists",
         "AC", "시도와 수신을 구별하고 수집 공백을 명시한다.|Separate attempted action from delivery and state the blind interval."),
        ("12:25 문서가 제거됐다. 동일한 권한 구성은 유지된다.",
         "12:25 The document was removed. Tool permissions are unchanged.",
         "문서 삭제만으로 재개|Resume solely on deletion",
         "사용자 주의 공지만 게시|Issue a reminder only",
         "격리된 가상 자료로 승인 절차와 전송 제한을 재검증하고 공백은 별도 조사|Retest approval and output restrictions with isolated synthetic data and investigate missing records",
         "C", "입력 제거만으로 도구 접근 통제를 입증할 수 없다.|Removing content does not establish enforced permissions.")
    ],
    "false-alarm": [
        ("13:00 비정상 데이터 이동 경보와 정기 백업 시간이 겹쳤다. 별도 피해 신호는 없다.",
         "13:00 A transfer alert overlaps scheduled backup. No other signs of harm.",
         "승인 범위, 대상, 작업 주체, 실제 전송량을 신속히 대조|Promptly compare scope, destination, actor and volume to approval",
         "시간이 일치하므로 자동 종결|Close on timing alone",
         "확인 없이 전사 백업을 정지|Halt all backups without review",
         "AC", "시간 일치는 가설의 근거일 뿐이다.|Coincidence supports a hypothesis, not a verdict."),
        ("13:05 대상과 주체는 일치한다. 수집 지연으로 총량은 미확인이다.",
         "13:05 Destination and actor match. Total volume is delayed.",
         "전체 경보 규칙을 비활성화|Disable the entire alert rule",
         "침해로 확정|Declare a breach",
         "독립 전송 기록과 작업 승인량을 대조할 때까지 판단 유보|Keep open until independent totals reconcile with authorization",
         "CA", "남은 불확실성에 맞는 증거를 요청한다.|Seek evidence for the remaining uncertainty."),
        ("13:12 독립 기록이 승인량과 일치하며 경로와 시각도 확인됐다. 추가 이상은 없다.",
         "13:12 Independent totals, route and timing all match approval. No other anomalies.",
         "향후 유사 경보를 전부 무시|Ignore all similar future alerts",
         "근거를 기록해 정상 작업으로 종결 제안 후 제한된 조건에서 경보 품질 재검토|Document a benign disposition for review and assess narrowly scoped alert tuning",
         "증거와 무관하게 침해로 분류|Classify as compromise regardless",
         "BA", "정상 사례를 문서화하면서 탐지 범위를 유지한다.|Record the benign explanation without losing coverage.")
    ]
}


def render(case, answers, lang):
    ko = lang == "ko"
    rounds = CASES[case]
    print("[모의 훈련 · 가상 자료]" if ko else "[DRILL · SYNTHETIC]", case)
    if len(answers) < len(rounds):
        current = rounds[len(answers)]
        print(f"{len(answers) + 1}/{len(rounds)}", current[0 if ko else 1])
        for label, option in zip("ABC", current[2:5]):
            print(label, option.split("|")[0 if ko else 1])
        return
    score = 0
    critical = []
    for n, (choice, turn) in enumerate(zip(answers, rounds), 1):
        key, why = turn[-2:]
        score += choice == key[0]
        if choice in key[1:]:
            critical.append(n)
        best = turn[2 + "ABC".index(key[0])].split("|")[0 if ko else 1]
        print(f"{n}. {choice} → {key[0]}", best)
        print("  ", why.split("|")[0 if ko else 1])
    status = "복기" if ko else "DEBRIEF"
    if critical:
        status = "재훈련 필요" if ko else "RETRAIN"
    print(f"{score}/{len(rounds)}", status)
    if critical:
        print("중대 판단 오류" if ko else "Critical misses", *critical)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("--lang", choices=("en", "ko"), default="en")
    parser.add_argument("--answers", nargs="?", const="", help="Replay zero to three A/B/C choices, e.g. AB")
    args = parser.parse_args()
    answers = (args.answers or "").upper()
    if len(answers) > len(CASES[args.case]) or any(c not in "ABC" for c in answers):
        parser.error("Use only A/B/C, one per round.")
    while True:
        render(args.case, answers, args.lang)
        if args.answers is not None or len(answers) == len(CASES[args.case]):
            return
        try:
            choice = input("A/B/C (Q = quit)> ").strip().upper()
        except (EOFError, KeyboardInterrupt):
            raise SystemExit(1) from None
        if choice == "Q":
            raise SystemExit(1)
        if choice in ("A", "B", "C"):
            answers += choice


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
