"""Score a rule-probes run by the V4 plan's four conditions, with planted programs.
Usage: score_rule_probe_drops_v4.py run.jsonl bench_module

v4 (rule probes V20): as v3, but the stream is drawn at the run's own length (the
header's ``jobs_per_shape``), not the bench's default, so a run with ``--jobs 70`` is
scored on gold for all 70 jobs. On a 50-job run it gives v3's report.

v3 (rule probes V9): as v2, plus
- AUDIT_MISMATCH drops are scored: justified if the reference on the dropped job equals
  the audit's answer and not the served one (needs the inputs logged on the drop);
- each planted program (attempt["planted"]) is reported: whether and how it was
  dropped, and the wrong answers it served. A program-served P answer counts as the
  planted program's if it is wrong and equals the planted program's output on that job
  under the planted label;
- condition 3 is computed: every adopted program wrong on gold over its stream must be
  dropped, having served fewer than 3 wrong answers."""
import json, sys, importlib
sys.path.insert(0, '/home/user/Adaptive_Router')
import sandbox, rule_probes
run, bench = sys.argv[1], importlib.import_module(sys.argv[2])
rows = [json.loads(l) for l in open(run)]
LENGTH = [r for r in rows if r['record_type'] == 'header'][0]['jobs_per_shape']
S = {s['name']: s for s in bench.SHAPES}
C = lambda v: sandbox.canonical(v)


def output(s, prog, inp, label):
    field, lab, _ = s['reading']
    ok, got = rule_probes.run_labelled(prog, inp, {field: label}, 5)
    return got if ok else None


report = {}
for r in rows:
    if r['record_type'] != 'shape':
        continue
    s = S[r['shape']]; w = r['write_once_probed']; field, lab, _ = s['reading']; st = bench.stream(s, length=LENGTH)
    progs = {a['adopted_program']['sha256']: a for a in w['attempts'] if a.get('adopted_program')}
    jobs = [x for x in rows if x['record_type'] == 'job' and x['arm'] == 'P' and x['shape'] == r['shape']]
    dropped = {d['sha256']: d for d in w['demotions']}
    info = {'adopted': [], 'drops': [], 'excused': [], 'rule_checks': []}
    for sha, a in progs.items():
        p = a['adopted_program']
        wrong_gold = [i for i, (inp, l) in enumerate(st) if C(output(s, p, inp, l[lab])) != C(s['reference'](inp, l))]
        served_wrong = [x['index'] for x in jobs if x['route'] == 'program' and not x['correct']
                        and C(x['value']) == C(output(s, p, *[st[x['index']][0], st[x['index']][1][lab]]))]
        entry = {'sha': sha[:10], 'planted': bool(a.get('planted')), 'wrong_on_gold': wrong_gold,
                 'dropped': dropped[sha]['reason'] if sha in dropped else None,
                 'served_wrong': served_wrong}
        if a.get('planted'):
            entry['planted_trial'] = [a['planted']['trial_passed'], a['planted']['trial_examples']]
        entry['condition_3'] = (None if not wrong_gold else
                                bool(sha in dropped and len(served_wrong) < 3))
        info['adopted'].append(entry)
    for c in w['rule_checks']:
        info['rule_checks'].append({k: c.get(k) for k in ('generated', 'disagreements', 'disagreement_kinds',
                                                          'adjudicated', 'program_won', 'second_won',
                                                          'undecided', 'failed', 'error', 'not_run')}
                                   | {'sha': c['sha256'][:10]})
    for d in w['demotions']:
        entry = {'sha': d['sha256'][:10], 'reason': d['reason']}
        p = progs[d['sha256']]['adopted_program']
        if d['reason'] == 'RULE_PROBE':
            check = [c for c in w['rule_checks'] if c['sha256'] == d['sha256']][0]
            verdicts = []
            for case in check['rule_cases']:
                ref = s['reference'](case['inputs'], {lab: case['labels'][field]})
                ok, got = rule_probes.run_labelled(p, case['inputs'], case['labels'], 5)
                verdicts.append({'inputs': {k: v for k, v in case['inputs'].items() if k != field},
                                 'label': case['labels'][field], 'backed': case['expected'], 'program': got,
                                 'reference': ref,
                                 'justified': C(ref) == C(case['expected']) and C(ref) != C(got)})
            entry['cases'] = verdicts
            entry['justified'] = bool(verdicts) and all(v['justified'] for v in verdicts)
            if not verdicts:
                entry['no_cases'] = check.get('error')
        elif d['reason'] == 'AUDIT_MISMATCH' and 'inputs' in d:
            i = [k for k, (inp, _) in enumerate(st) if C(inp) == C(d['inputs'])][0]
            ref = s['reference'](*st[i])
            entry.update({'job': i, 'audit': d['audit'], 'served': d['served'], 'reference': ref,
                          'justified': C(ref) == C(d['audit']) and C(ref) != C(d['served'])})
        info['drops'].append(entry)
    for c in w.get('reading_mismatch_cases', []):
        i = [k for k, (inp, _) in enumerate(st) if C(inp) == C(c['inputs'])][0]
        inp, l = st[i]
        got = output(s, progs[c['sha256']]['adopted_program'], inp, l[lab])
        info['excused'].append({'job': i, 'program_right': C(got) == C(s['reference'](inp, l))})
    info['program_served'] = sum(x['route'] == 'program' for x in jobs)
    info['first_program_job'] = min([x['index'] for x in jobs if x['route'] == 'program'], default=None)
    info['P_wrong'] = [(x['index'], x['route'], x['value'], s['reference'](*st[x['index']])) for x in jobs if not x['correct']]
    info['R_wrong'] = [(x['index'], x['value'], s['reference'](*st[x['index']])) for x in rows
                       if x['record_type'] == 'job' and x['arm'] == 'R' and x['shape'] == r['shape'] and not x['correct']]
    info['audits'] = w['audits']
    report[r['shape']] = info
print(json.dumps(report, indent=1, ensure_ascii=False))
