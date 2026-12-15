# Offline packet v1

Use Python 3.10+ with the standard library. Run from the installed skill folder. Feed only a reviewed local packet through standard input. Never pass a raw log, secret, filename from an artifact or untrusted argument. Use trusted date and duration values.

```sh
python -I scripts/assess.py --as-of 2026-03-08 --days 30 < packet.json
```

PowerShell equivalent

```powershell
Get-Content -Raw -LiteralPath .\packet.json | python -I scripts/assess.py --as-of 2026-03-08 --days 30
$LASTEXITCODE
```

```json
{"scope":"S0001","incident":"unknown","records":[
  {"control":"access","ref":"E0001","date":"2026-03-01","result":"inconclusive"}
]}
```

- One JSON object, UTF-8, optional BOM, at most 65,536 bytes and 256 observations. Exact keys as shown. No duplicate keys or extra fields. Scope is S plus four ASCII digits. Each unique observation uses E plus four ASCII digits. Keep the ID mapping private.
- Incident is unknown, none-reported, suspected or confirmed. Use unknown when status was not assessed. Do not downgrade live concerns based on a packet. Dates are UTC calendar dates YYYY-MM-DD through the explicit cutoff inclusive. Exclude evidence collected after the cutoff. Reject ambiguous timestamps pending clarification.
- Use the exact control keys in [control tests](controls.md). Each result is met, gap or inconclusive. Encode met only after the complete control was evidenced in scope. A partial positive is inconclusive. A demonstrated failure is a gap. For no evidence omit the row. Keep separate contradictory observations. The tool cannot authenticate or classify evidence.
- Choose an approved maximum age of 1–365 days. The boundary day is current. If policy varies, use a disclosed conservative minimum or assess manually. A new deployment may invalidate evidence sooner. Do not reuse displaced positive observations.
- This is an open-items snapshot. Retain every unresolved gap even when old. Archive a gap outside the packet only with recorded disposition, reviewer and scoped retest. Keep historical packets for audit under local retention policy. Do not edit history to clear a hold.

## Evaluation order

For each control, any gap with current met evidence yields conflict. Any other gap remains gap. Otherwise no rows means missing, only expired rows means stale, any current inconclusive means inconclusive, and remaining current support means supported. The JSON report lists all control rows, stale references, checks and counts of present states. Absent counts are zero.

| Exit | Decision | First applicable condition |
|---|---|---|
| 2 | Invalid, no report | Invalid input or arguments. Stop and correct. |
| 4 | ESCALATE | Suspected or confirmed incident |
| 3 | HOLD | Gap or conflict |
| 1 | REVIEW | Unknown incident status or incomplete current support |
| 0 | READY_FOR_REVIEW | All twelve supported and none reported |

Treat unexpected exits or missing output as an error. An invalid packet must never suppress incident handoff. Output contains opaque identifiers and assessment status, still sensitive. There is no deployment permission, automatic exception or assurance of safety. The helper makes no network requests and writes only to stdout and stderr. The host agent and shell have separate data handling policies.
