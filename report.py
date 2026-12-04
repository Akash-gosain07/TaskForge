"""Render a self-contained evidence dashboard, never inventing absent results."""
import argparse, html, json, pathlib, hashlib
from collections import defaultdict
def main():
    p=argparse.ArgumentParser();p.add_argument('--tasks',default='tasks');p.add_argument('--evidence',default='harbor_evidence');p.add_argument('--mutations',default='local_evidence');p.add_argument('--out',default='report');a=p.parse_args()
    tasks=pathlib.Path(a.tasks);out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
    def load(path,default):
        return json.loads(path.read_text()) if path.is_file() else default
    m=load(tasks/'manifest.json',{});rows=load(pathlib.Path(a.evidence)/'summary.json',[]);mut=load(pathlib.Path(a.mutations)/'summary.json',[])
    lookup={(x['task'],x['agent']):x for x in rows}
    mutations={x['task']:x for x in mut}
    dirs=sorted(d for d in tasks.glob('*') if (d/'task.toml').exists())
    data=[]
    for d in dirs:
        nodes=load(d/'tests/fail_to_pass.json',[])
        x=mutations.get(d.name,{})
        codes=x.get('exit_codes',{})
        detected=sum(v==1 and bool(x.get('details',{}).get(k,{}).get('failures')) and not x.get('details',{}).get(k,{}).get('errors') for k,v in codes.items() if k.startswith('mutant'))
        total=sum(k.startswith('mutant') for k in codes)
        data.append(dict(task=d.name,checks=len(nodes),nop=lookup.get((d.name,'nop')),oracle=lookup.get((d.name,'oracle')),mutants_detected=detected,mutants_total=total))
    accepted=sum(x.get('accepted') is True for x in lookup.values() if x.get('task') in {d.name for d in dirs} and x.get('agent') in ('nop','oracle'))
    summary=dict(base_commit=m.get('base_commit'),seed=m.get('seed'),regression_count=m.get('regression_count'),accepted_trials=accepted,expected_trials=10,tasks=data)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    def e(v):return html.escape(str(v))
    def trial(v):return 'Not available' if not v else e(v.get('rewards'))+(' / PASS' if v.get('accepted') else ' / FAIL')
    body=''.join(f"<tr><td>{e(x['task'])}</td><td>{x['checks']}</td><td>{trial(x['nop'])}</td><td>{trial(x['oracle'])}</td><td>{x['mutants_detected']}/{x['mutants_total']}</td></tr>" for x in data)
    status='INCOMPLETE / FAILED'
    if accepted==10 and len(rows)==10 and len(dirs)==5 and all(x['mutants_total']>0 and x['mutants_detected']==x['mutants_total'] for x in data):
        status='VALIDATED'
    elif m and not rows:
        status='HARBOR VALIDATION PENDING'
    cards=''.join(f'<article><small>{e(k)}</small><strong>{e(v)}</strong></article>' for k,v in [('Task packages',len(dirs)),('Accepted Harbor trials',f'{accepted}/10'),('Regression nodes',m.get('regression_count','Unavailable')),('Feature checks',sum(x['checks'] for x in data))])
    def panel(title, content):
        return f'<details><summary>{e(title)}</summary><pre>{e(content)}</pre></details>'

    explorer = []
    for directory in dirs:
        panels = []
        for title, relative in [('Instructions', 'instruction.md'), ('Reference patch', 'solution/reference.patch'), ('Feature tests', 'tests/test_feature.py')]:
            source = directory / relative
            panels.append(panel(title, source.read_text(encoding='utf-8') if source.is_file() else 'Artifact unavailable'))
        for agent in ('nop', 'oracle'):
            record = lookup.get((directory.name, agent))
            panels.append(panel(f'Harbor · {agent}', json.dumps(record, indent=2) if record else 'Trial unavailable'))
            log = pathlib.Path(a.evidence) / directory.name / (agent + '.log')
            if log.is_file():
                panels.append(panel(f'{agent} execution log', log.read_text(encoding='utf-8', errors='replace')))
        mutation = mutations.get(directory.name)
        panels.append(panel('Mutation lab · recorded outcomes', json.dumps(mutation, indent=2) if mutation else 'Mutation evidence unavailable'))
        explorer.append(f'<article id="task-{e(directory.name)}"><h3>{e(directory.name)}</h3>{"".join(panels)}</article>')
    from string import Template
    template = pathlib.Path(__file__).with_name('dashboard.html').read_text(encoding='utf-8')
    options = ''.join(f'<option value="task-{e(d.name)}">{e(d.name)}</option>' for d in dirs)
    doc = Template(template).substitute(status=e(status.capitalize()), seed=e(m.get('seed','Unavailable')), baseline=e(m.get('base_commit','Unavailable')), cards=cards, rows=body, explorer=''.join(explorer), options=options)
    (out/'index.html').write_text(doc,encoding='utf-8')
    files=[p for d in dirs for p in d.rglob('*') if p.is_file()]
    (out/'checksums.json').write_text(json.dumps({p.relative_to(tasks).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)},indent=2))
if __name__=='__main__':main()
