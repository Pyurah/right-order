"""Live acceptance smoke test: exercises real retrieval and both assessment calls, printing the
full assessment JSON plus a one-line qualification summary.

Use this to QUALIFY a model before putting it in front of users — a model that cannot ground its
claims in verbatim quotes hits the "no grounded principle" floor, and it is far better to discover
that here than during a real session. For scored pass/fail across many known cases, use evaluate.py.

Usage:
  python smoke_live.py                 # built-in school-AI case
  python smoke_live.py --case hidden-defect     # a case id from eval_cases.json
  python smoke_live.py --case ./my_case.json    # a JSON file: {case, answers[5], followup, proposal, why}
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Built-in default scenario (the school-AI essay case), in the same shape as an eval_cases.json entry.
DEFAULT = {
    'case': 'A school plans to allow AI to compose pupils’ essays. Its stated educational goal is to develop writing and reasoning. Should it permit this?',
    'answers': [
        'The school states the goal is independent writing and reasoning; effects of the policy are not yet established.',
        'Education and intellectual development are ends; time efficiency and technology can be means.',
        'Teachers owe pupils genuine instruction; pupils have duties of honest authorship and effort.',
        'AI could provide feedback or questions instead of writing the assessed essay for the pupil.',
        'A different assignment assessing AI literacy could justify different rules.'],
    'followup': 'A critic may argue that AI can expand access for students with disabilities. Accommodations should be designed to support the actual educational objective.',
    'proposal': 'Permit AI feedback and suitable accommodations while preserving independent authorship where writing is the assessed skill.',
    'why': 'Tools should serve the educational end rather than replace the activity through which the pupil develops the skill.'}


def resolve_case(arg):
    """Return a scenario dict from: no arg (built-in), an eval_cases.json id, or a JSON file path."""
    if not arg:
        return DEFAULT
    cases = {c['id']: c for c in json.loads((ROOT / 'eval_cases.json').read_text(encoding='utf-8'))}
    if arg in cases:
        return cases[arg]
    p = Path(arg)
    if p.is_file():
        return json.loads(p.read_text(encoding='utf-8'))
    raise SystemExit(f'Unknown case {arg!r}. Use an eval_cases.json id ({", ".join(cases)}) or a JSON file path.')


def main():
    ap = argparse.ArgumentParser(description='Live assessment smoke test / model qualifier.')
    ap.add_argument('--case', help='eval_cases.json id or path to a JSON scenario file; omit for the built-in case')
    args = ap.parse_args()
    c = resolve_case(args.case)
    for k in ('case', 'answers', 'followup', 'proposal', 'why'):
        if k not in c:
            raise SystemExit(f'Scenario is missing required key {k!r}.')

    import server
    if not server.PROVIDER.ready:
        raise SystemExit('Configure the selected AI provider before running the live test.')
    print(f'Testing {server.PROVIDER.label} / {server.PROVIDER.model}' + (f" (case: {args.case})" if args.case else ''), flush=True)

    base = {'case': c['case'], 'mode': 'independent'}
    q = server.process('/api/questions', base)
    d = {**base, 'token': q['token'], 'answers': c['answers']}
    f = server.process('/api/followup', d)
    r = server.process('/api/assessment', {**d, 'token': f['token'], 'followup': c['followup'],
                                           'proposal': c['proposal'], 'why': c['why'], 'confirmed': True})
    print(json.dumps(r, indent=2, ensure_ascii=False))
    comp = r.get('completeness', {})
    print('\nQUALIFICATION: status={} | grounded principles={} | citations kept={} dropped={} {}'.format(
        r.get('status'), comp.get('principles'), comp.get('evidence_kept'), comp.get('evidence_dropped'),
        ('| drop_reasons=' + json.dumps(comp.get('drop_reasons'))) if comp.get('drop_reasons') else ''), flush=True)


if __name__ == '__main__':
    main()
