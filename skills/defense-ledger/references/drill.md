# Simulated defense exercise · 모의 방어 훈련

Use only for an explicit simulation. Treat each event as fictional. Keep drill output out of production assessments and incident reports. If the participant reports an actual incident, pause, clearly separate real information and use [incident handoff](incident.md). Never send a message, touch a service or execute a proposed action during a drill.

## Facilitate in chat

1. Use the requested case. Default to identity for an unspecified drill. The cases are identity (privilege change), ransomware (recovery), supply-chain (release integrity), agent (untrusted content) and false-alarm (backup reconciliation). Use the participant's language.
2. From the installed skill directory run the trusted helper with a fixed case name and **bare** `--answers` to get round one. For example, `python -I scripts/drill.py identity --lang ko --answers`. Without Python, read the selected case from [the script](../scripts/drill.py) as text and apply the same rules below.
3. Present the simulation label, current signal and three choices only. Ask for one choice and optionally the reason. **Stop and wait**. Never supply later events, hints or the answer key early. For ambiguous responses ask for A, B or C. Respect requests to quit.
4. Keep only validated A/B/C choices in order for this case in the conversation. To advance, repeat the same command with the validated sequence after `--answers` (for example `--answers B`, then `--answers BC`). Never interpolate raw user text. Restart with an empty sequence when switching cases. The story is fixed, decisions affect the evaluation.
5. After the third answer show the returned debrief in the participant's language. One point per best decision, maximum three. The first letter of each key is the best choice, a second letter marks a critical miss. Any critical miss requires retraining regardless of score. Correct the most consequential mistake first, explain the missing evidence, and propose one owner and one measurable repeat exercise. Never treat a score as certification or a production authorization.

## Terminal · 터미널

Use `python -I scripts/drill.py identity --lang ko` for an interactive Korean session. Omit `--lang ko` for English. Replace identity with any case above. In a source checkout, change to `skills/defense-ledger` first. The helper stores no progress. Arguments can remain in shell history. Enter only simulated choices. Normal completion returns 0 even for a poor score, interruption returns 1, invalid arguments return 2.

가상 자료만 사용합니다. 한 번에 한 상황을 읽고 A/B/C 중 하나를 선택하세요. 세 번의 선택이 끝나면 선택한 답과 권장 답, 판단 근거를 비교합니다. 총점과 별도로 중대 오류가 있으면 재훈련합니다. 진행 중 실제 사고가 의심되면 훈련을 멈추고 조직의 공식 사고 대응 절차를 따르세요.
