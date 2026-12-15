"""Offline review of sanitized assertions. See references/contract.md."""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import date

CONTROLS = {
    "ownership": "Identify the accountable service owner and approved scope.",
    "inventory": "Reconcile deployed assets and data flows with the inventory.",
    "access": "Reconcile effective privileged grants with signed decisions.",
    "secrets": "Check rotation evidence and filtered output at each boundary.",
    "baseline": "Compare effective settings with the approved baseline.",
    "build": "Match the deployed digest to source, builder and release policy.",
    "telemetry": "Trace a benign test event to a restricted audit store.",
    "alerting": "Confirm a test alert reached an acknowledging responder.",
    "response": "Review a timed exercise and authority for containment.",
    "change": "Verify change approval, stop conditions and rollback rehearsal.",
    "backups": "Check isolation, retention and independent recovery access.",
    "restore": "Compare isolated restore integrity, RTO and RPO with targets.",
}
LIMIT = 65536


def require(condition):
    if not condition:
        raise ValueError("invalid assessment")


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def iso(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value))
    return date.fromisoformat(value)


def assess(data, as_of, days):
    require(type(days) is int and 1 <= days <= 365)
    require(isinstance(data, dict) and data.keys() == {"scope", "incident", "records"})
    scope = data["scope"]
    require(isinstance(scope, str) and re.fullmatch(r"S[0-9]{4}", scope))
    incident = data["incident"]
    require(incident in ("unknown", "none-reported", "suspected", "confirmed"))
    records = data["records"]
    require(isinstance(records, list) and len(records) <= 256)
    grouped = {key: [] for key in CONTROLS}
    seen = set()
    for record in records:
        require(isinstance(record, dict) and record.keys() == {"control", "ref", "date", "result"})
        control, ref = record["control"], record["ref"]
        require(isinstance(control, str) and control in grouped)
        require(isinstance(ref, str) and re.fullmatch(r"E[0-9]{4}", ref) and ref not in seen)
        seen.add(ref)
        require(record["result"] in ("met", "gap", "inconclusive"))
        age = (as_of - iso(record["date"])).days
        require(age >= 0)
        grouped[control].append((ref, record["result"], age))

    rows = []
    for key, observations in grouped.items():
        current = {value for _, value, age in observations if age <= days}
        stale = sorted(ref for ref, _, age in observations if age > days)
        if any(value == "gap" for _, value, _ in observations):
            state = "conflict" if "met" in current else "gap"
        elif not observations:
            state = "missing"
        elif not current:
            state = "stale"
        elif "inconclusive" in current:
            state = "inconclusive"
        else:
            state = "supported"
        rows.append(dict(control=key, state=state, refs=sorted(x[0] for x in observations),
                         stale_refs=stale, check=CONTROLS[key]))
    counts = Counter(row["state"] for row in rows)
    if incident in ("suspected", "confirmed"):
        decision = "ESCALATE"
    elif counts["gap"] or counts["conflict"]:
        decision = "HOLD"
    elif incident == "unknown" or counts["supported"] != len(rows):
        decision = "REVIEW"
    else:
        decision = "READY_FOR_REVIEW"
    return dict(version=1, scope=scope, as_of=as_of.isoformat(), max_age_days=days,
                incident=incident, decision=decision, counts=counts, controls=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", required=True, type=iso)
    parser.add_argument("--days", required=True, type=int)
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read(LIMIT + 1)
        require(len(raw) <= LIMIT)
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
        report = assess(data, args.as_of, args.days)
    except (ValueError, RecursionError):
        print("Invalid input. Check contract.md and assessment dates.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return {"READY_FOR_REVIEW": 0, "REVIEW": 1, "HOLD": 3, "ESCALATE": 4}[report["decision"]]


if __name__ == "__main__":
    sys.exit(main())
