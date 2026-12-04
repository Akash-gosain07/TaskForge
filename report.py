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
    doc=f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TaskForge | Evidence</title><style>
:root{{color-scheme:dark;font:16px system-ui;background:#0b1220;color:#e7edf6}}body{{max-width:1120px;margin:auto;padding:40px 24px}}h1{{font-size:44px;letter-spacing:-2px;margin:15px 0}}small,p{{color:#a9b9ce}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:30px 0}}article,section{{background:#142035;border:1px solid #314158;border-radius:14px;padding:22px}}strong{{display:block;font-size:32px;margin-top:8px}}table{{border-collapse:collapse;width:100%;text-align:left}}td,th{{padding:14px;border-bottom:1px solid #314158}}.scroll{{overflow-x:auto}}a{{color:#8ed9cb}}code{{overflow-wrap:anywhere}}input{{padding:10px;background:#0b1220;color:white;border:1px solid #52627a;border-radius:6px}}</style>
<small>TASKFORGE / BENCHMARK CONTROL CENTER</small><h1>Validation evidence</h1><p>{status} · Seed {e(m.get('seed','Unavailable'))}</p><p>Baseline <code>{e(m.get('base_commit','Unavailable'))}</code></p><div class="grid">{cards}</div><section><h2>Task-level matrix</h2><label>Filter tasks <input id="filter" placeholder="Search task name"></label><div class="scroll"><table><thead><tr><th>Task</th><th>Checks</th><th>NOP reward</th><th>Oracle reward</th><th>Mutations killed</th></tr></thead><tbody>{body}</tbody></table></div></section><p>Generated from execution artifacts. Missing evidence is never treated as success. <a href="summary.json">Machine-readable summary</a>.</p><script>document.getElementById('filter').addEventListener('input',e=>document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(e.target.value.toLowerCase())));</script></html>"""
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
        explorer.append(f'<article><h3>{e(directory.name)}</h3>{"".join(panels)}</article>')
    styles = """<style>body{padding:clamp(16px,4vw,48px);line-height:1.5}h1{font-size:clamp(34px,6vw,64px)}
    summary{cursor:pointer;padding:12px 0;color:#a4ead9}details+details{border-top:1px solid #314158}
    pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.65 ui-monospace,monospace}
    :focus-visible{outline:3px solid #ffdb79;outline-offset:3px}#explorer article{margin:12px 0}
    h3{font-size:1.35rem;margin:0 0 8px}nav{display:flex;gap:1.5em;flex-wrap:wrap;margin:1em 0}
    @media(max-width:500px){section,article{padding:14px}input{max-width:90%}}</style>"""
    doc = doc.replace('</style>', '</style>' + styles, 1).replace('<div class="grid">', '<nav aria-label="Evidence navigation"><a href="#matrix">Validation</a><a href="#explorer">Task explorer</a><a href="checksums.json" download>Export checksums</a></nav><div class="grid">', 1)
    doc = doc.replace('<h2>Task-level matrix', '<h2 id="matrix">Task-level matrix').replace('<script>', '<section id="explorer"><h2>Task explorer</h2>' + ''.join(explorer) + '</section><script>', 1)
    (out/'index.html').write_text(doc,encoding='utf-8')
    files=[p for d in dirs for p in d.rglob('*') if p.is_file()]
    (out/'checksums.json').write_text(json.dumps({p.relative_to(tasks).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)},indent=2))
if __name__=='__main__':main()
