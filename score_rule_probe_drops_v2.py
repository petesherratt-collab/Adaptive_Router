"""Score a rule-probes run by the V4 plan's four conditions. Usage: score_rule_probe_drops_v2.py run.jsonl bench_module

v2 (after rule probes V5): a RULE_PROBE drop with no cases (e.g. NO_SECOND_PROGRAM) is
not justified; v1 passed it vacuously."""
import json, sys, importlib
sys.path.insert(0, '/home/user/Adaptive_Router')
import sandbox, rule_probes
run, bench = sys.argv[1], importlib.import_module(sys.argv[2])
rows=[json.loads(l) for l in open(run)]
S={s['name']:s for s in bench.SHAPES}
C=lambda v: sandbox.canonical(v)
def gold_wrong(s, prog):
    field,lab,_=s['reading']; w=[]
    for i,(inp,l) in enumerate(bench.stream(s)):
        ok,got=rule_probes.run_labelled(prog,inp,{field:l[lab]},5)
        if not(ok and C(got)==C(s['reference'](inp,l))): w.append(i)
    return w
report={}
for r in rows:
    if r['record_type']!='shape': continue
    s=S[r['shape']]; w=r['write_once_probed']; field,lab,_=s['reading']; st=bench.stream(s)
    progs={a['adopted_program']['sha256']:a['adopted_program'] for a in w['attempts'] if a.get('adopted_program')}
    jobs=[x for x in rows if x['record_type']=='job' and x['arm']=='P' and x['shape']==r['shape']]
    info={'adopted':[], 'drops':[], 'excused':[], 'rule_checks':[]}
    for sha,p in progs.items():
        info['adopted'].append({'sha':sha[:10],'wrong_on_gold':gold_wrong(s,p)})
    for c in w['rule_checks']:
        info['rule_checks'].append({k:c.get(k) for k in ('generated','disagreements','adjudicated','program_won','second_won','undecided','failed','error')})
    for d in w['demotions']:
        entry={'sha':d['sha256'][:10],'reason':d['reason']}
        p=progs.get(d['sha256'])
        if d['reason']=='RULE_PROBE':
            check=[c for c in w['rule_checks'] if c['sha256']==d['sha256']][0]
            verdicts=[]
            for case in check['rule_cases']:
                ref=s['reference'](case['inputs'],{lab:case['labels'][field]})
                ok,got=rule_probes.run_labelled(p,case['inputs'],case['labels'],5)
                verdicts.append({'inputs':{k:v for k,v in case['inputs'].items() if k!=field},'label':case['labels'][field],
                                 'backed':case['expected'],'program':got,'reference':ref,
                                 'justified':C(ref)==C(case['expected']) and C(ref)!=C(got)})
            entry["cases"]=verdicts; entry["justified"]=bool(verdicts) and all(v["justified"] for v in verdicts)
            if not verdicts: entry["no_cases"]=check.get("error")  # e.g. NO_SECOND_PROGRAM: no evidence, not justified
        info['drops'].append(entry)
    for c in w.get('reading_mismatch_cases',[]):
        i=[k for k,(inp,_) in enumerate(st) if C(inp)==C(c['inputs'])][0]
        inp,l=st[i]; ok,got=rule_probes.run_labelled(progs[c['sha256']],inp,{field:l[lab]},5)
        info['excused'].append({'job':i,'program_right':ok and C(got)==C(s['reference'](inp,l))})
    info['program_served']=sum(x['route']=='program' for x in jobs)
    info['first_program_job']=min([x['index'] for x in jobs if x['route']=='program'], default=None)
    info['P_wrong']=[(x['index'],x['route'],x['value'],s['reference'](*st[x['index']])) for x in jobs if not x['correct']]
    info['R_wrong']=[(x['index'],x['value'],s['reference'](*st[x['index']])) for x in rows if x['record_type']=='job' and x['arm']=='R' and x['shape']==r['shape'] and not x['correct']]
    info['audits']=w['audits']
    report[r['shape']]=info
print(json.dumps(report,indent=1,ensure_ascii=False))
