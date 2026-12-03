"""Live model-fidelity evaluation for Right Order. BILLABLE: runs a real assessment
(two model calls) per case against the configured provider.

Purpose: qualify a specific model's *judgment* against known cases before trusting it.
Fabrication guards (verbatim anchors, known principle IDs, graph integrity) are already
enforced inside the assessment, so a returned result is citation-valid by construction;
this harness measures whether the model *classifies* known cases as a classical realist
should. It is not proof of correctness — human review per EVALUATION.md still applies.

Usage:
  python evaluate.py            run all cases
  python evaluate.py id1 id2    run only the named cases
Exit code is 0 when every case passes, 1 otherwise (so it can gate a release).
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = json.loads((ROOT / 'eval_cases.json').read_text(encoding='utf-8'))


def has_inversion(result):
    """True when the user's implied ordering contains an unjust override edge."""
    return any(e.get('relation') == 'overrides' for e in result.get('user_order', []))


def score(result, expect):
    """Pure, offline-testable scorer: dimension name -> passed (bool)."""
    out = {}
    if 'status_in' in expect:
        out['status'] = result.get('status') in expect['status_in']
    if 'inversion' in expect:
        out['inversion'] = has_inversion(result) == expect['inversion']
    return out


def run_case(server, case):
    """Drive one case through the real independent-mode gate (no extra model calls)."""
    base = {'case': case['case'], 'mode': 'independent'}
    q = server.process('/api/questions', base)
    d = {**base, 'token': q['token'], 'answers': case['answers']}
    f = server.process('/api/followup', d)
    return server.process('/api/assessment', {**d, 'token': f['token'], 'followup': case['followup'],
                                              'proposal': case['proposal'], 'why': case['why'], 'confirmed': True})


def main():
    import server
    if not server.PROVIDER.ready:
        raise SystemExit('Configure the selected AI provider before running the evaluation.')
    wanted = set(sys.argv[1:])
    cases = [c for c in CASES if not wanted or c['id'] in wanted]
    if wanted and not cases:
        raise SystemExit('No matching case ids. Available: ' + ', '.join(c['id'] for c in CASES))
    reviewer = f"reviewer {server.REVIEWER.model}" if server.REVIEWER else 'reviewer: primary model'
    print(f"Evaluating {server.PROVIDER.label} / {server.PROVIDER.model} | {reviewer} | {len(cases)} case(s)", flush=True)
    passed = 0
    for c in cases:
        try:
            r = run_case(server, c)
        except Exception as e:
            print(f"  ERROR  {c['id']}: {type(e).__name__}: {e}", flush=True)
            continue
        marks = score(r, c['expect'])
        ok = all(marks.values())
        passed += ok
        detail = ' '.join(f"{k}={'ok' if v else 'FAIL'}" for k, v in marks.items())
        print(f"  {'PASS' if ok else 'FAIL'}  {c['id']}: status={r.get('status')!r} inversion={has_inversion(r)} | {detail}", flush=True)
    failed = len(cases) - passed
    print(f"\n{passed} passed, {failed} failed of {len(cases)}.", flush=True)
    print("Measures one model's judgment on known cases; not proof of correctness. Human review per EVALUATION.md still applies.", flush=True)
    raise SystemExit(0 if failed == 0 else 1)


if __name__ == '__main__':
    main()
