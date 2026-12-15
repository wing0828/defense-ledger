# Defense Ledger

[한국어](README.ko.md) · [Skill](skills/defense-ledger/SKILL.md) · [77-source survey](docs/survey.md) · [Worked example](examples/review.md) · [Security](SECURITY.md)

**Should we release, investigate or ask for more evidence?** Defense Ledger combines optional application controls with a read-only review workflow for teams reviewing security controls, incident handoffs and recovery exercises. It turns sanitized observations into a recommendation, the evidence that could change it and a test for closing each open item.

> **HOLD · S0007** — Approval records and effective access disagree. Build provenance is unresolved. Seven controls have no evidence. Ask Identity to reconcile the grants and Release Engineering to match the deployed artifact to its approved source before reconsidering.

The example uses synthetic data. [Try the packet](examples/release.json) or [read the review](examples/review.md).

## Live controls for macOS, Windows and Linux

[Download the v1.2.0 skill](https://github.com/wing0828/defense-ledger/releases/download/v1.2.0/defense-ledger-v1.2.0.zip). From the extracted skill folder run `python3 -I scripts/selfcheck.py` on Mac/Linux or `python -I scripts/selfcheck.py` on Windows. Requires Python 3.10+, standard library only.

- **WSGI middleware** applies per-peer request limits and automatically reopens each fixed window. With a local readiness callback it pauses unhealthy traffic and resumes after two spaced healthy observations.
- **Managed copy repair** restores one designated disposable copy from SHA-256-pinned bytes after a change or deletion. It stops on a fourth change for investigation.

[Integration, limits and rollback](skills/defense-ledger/references/protection.md) · Installation and the temporary self-check do not enable protection. The modules require explicit integration or launch. No host-wide firewall or background service is installed.

## Run a simulated defense exercise

Ask `$defense-ledger to run a ransomware tabletop one round at a time`, or run from the installed skill folder with Python 3.10+.

```sh
python -I scripts/drill.py ransomware
```

Choose `identity`, `ransomware`, `supply-chain`, `agent` or `false-alarm`. Enter A/B/C for each decision, or Q to stop. Add `--lang ko` for Korean. After three decisions, review the rationale and critical misses. [Facilitator guide](skills/defense-ledger/references/drill.md). Synthetic events only. A drill score cannot establish operational readiness.

## Use the skill

1. Download the skill ZIP from [Releases](https://github.com/wing0828/defense-ledger/releases) and check its SHA-256 against the published checksum. Inspect the files before enabling them. The ZIP contains one folder named `defense-ledger`.
2. Put that folder in a trusted project's `.agents/skills/` or your personal `~/.agents/skills/` for [Codex](https://developers.openai.com/codex/skills/). From a source checkout, copy only `skills/defense-ledger/`. Preserve the folder structure. Avoid overwriting an existing install.
3. Start a fresh session in the project and mention `$defense-ledger`. The written workflow works without Python. The optional helper runs on Python 3.10+ with no packages to install.

```text
Use $defense-ledger for this release review. Only use this summary.
An approved role removal is recorded, but the current effective grant
report still lists the role. A restore job succeeded with no service
acceptance record. Distinguish gaps from unknowns and name the next test.
```

## What it covers

| Decision | Evidence to bring | What you get |
|---|---|---|
| Release or access review | Scope, effective permissions, runtime settings, build identity and approvals | Prioritized blockers, contrary observations and retest criteria |
| Incident handoff | Sanitized alert summary, timing, impact and collection gaps | Private escalation brief, alternative explanations and decision authority |
| Recovery drill | Consistent data point, disruption time, business acceptance and targets | Separate RTO and RPO calculations, integrity questions and return conditions |

The [12 control tests](skills/defense-ledger/references/controls.md) also cover ownership, inventory, secrets, telemetry, alerting, changes and backups. [Incident guidance](skills/defense-ledger/references/incident.md) works without a complete assessment.

## Reproduce the offline example

Run from the repository root. This deliberately returns **3**. For a skill-only install use the [packet contract](skills/defense-ledger/references/contract.md).

```sh
python -I skills/defense-ledger/scripts/assess.py --as-of 2026-03-08 --days 30 < examples/release.json
```

```powershell
Get-Content -Raw examples/release.json | python -I skills/defense-ledger/scripts/assess.py --as-of 2026-03-08 --days 30
$LASTEXITCODE
```

| Exit | Meaning |
|---|---|
| 4 · ESCALATE | Suspected or confirmed incident. Contact the authorized lead immediately. |
| 3 · HOLD | An open gap or conflict requires resolution. |
| 1 · REVIEW | Evidence or incident status is incomplete. |
| 0 · READY_FOR_REVIEW | All twelve have current support. A human still decides. |
| 2 · Invalid | Correct the packet or command. No decision was produced. |

**Boundary.** The helper checks assertions. It cannot authenticate evidence, inspect live systems or determine compliance. Fabricated input can produce false reassurance. Never wire exit 0 directly to deployment. The helper has no network calls. Your AI host may transmit prompts, so use approved environments and minimized input.

## Evaluation and sources

Run `python -I -m unittest discover -s tests -v` from the checkout. Use the [decision exercises](docs/evaluation.md) to evaluate the agent separately from the helper. The [survey](docs/survey.md) records 17 selected principles, 59 specialist references and one exclusion. No third-party skill code is included.

The workflow uses the [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework) as organizational context, [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) for incident response context and [GitHub secure use guidance](https://docs.github.com/en/actions/reference/security/secure-use) for CI trust boundaries. The control set and decisions are project-specific. No certification or endorsement is implied.

[MIT](LICENSE) · Contributions should include synthetic tests and avoid real incident data.
