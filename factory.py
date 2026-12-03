"""TaskForge: deterministic Click feature contract compiler."""
import argparse, ast, json, os, random, re, subprocess, sys, textwrap
from pathlib import Path
from feature_catalog import catalog as contracts, test_source
BASE="1d038f270701498433cb432f54db89f95f07a845"
URL="https://github.com/pallets/click.git"
def run(args,cwd=None,check=True):
    p=subprocess.run(args,cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",PYTEST_DISABLE_PLUGIN_AUTOLOAD="1"))
    if check and p.returncode: raise RuntimeError(p.stdout)
    return p
def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(data,encoding="utf-8")
def legacy_contracts(seed):
    r=random.Random(seed)
    sep=r.choice([",",";","|"]); n=r.choice([3,4,5]); prefix=r.choice(["app","svc","job"])
    lo,hi=r.choice([(1,9),(2,8),(3,12)])
    s,b=r.choice([("s","m"),("m","h")])
    yield ("delimited","DelimitedValues",f"Split on {sep!r}, trim fields, reject empty fields, return tuple.",
        f"parts=tuple(x.strip() for x in value.split({sep!r}))\nif not all(parts): self.fail('empty field',param,ctx)\nreturn parts",
        [(f"a{sep} b",("a","b")),("one",("one",)),(f" x {sep} y ",("x","y")),(f"a{sep}",None),(f"{sep}a",None),("",None)],("x.strip()","x"))
    yield ("mapping","UniqueAssignments","Parse comma-separated key=value pairs into a dict; trim both sides, reject missing equals, empty keys or values and duplicate keys; split on first equals.",
        "result={}\nfor item in value.split(','):\n    key,sep,val=item.partition('=')\n    key,val=key.strip(),val.strip()\n    if not sep or not key or not val or key in result: self.fail('invalid assignment',param,ctx)\n    result[key]=val\nreturn result",
        [("a=1,b=2",{"a":"1","b":"2"}),(" a = x=y ",{"a":"x=y"}),("x=0",{"x":"0"}),("a=1,a=2",None),("a",None),("=b",None),("a=",None)],(" or key in result",""))
    yield ("duration","UnitDuration",f"Accept ASCII nonnegative integers immediately followed by {s!r} or {b!r}; return integer in {s} units, one {b} equals 60 {s}; reject other input.",
        f"m=re.fullmatch(r'([0-9]+)({s}|{b})',value)\nif not m: self.fail('invalid duration',param,ctx)\nreturn int(m[1])*(60 if m[2]=={b!r} else 1)",
        [(f"2{b}",120),(f"0{s}",0),(f"12{s}",12),(f"-1{s}",None),(f"1.5{b}",None),("12",None),(f"2{b} ",None)],("60 if","1 if"))
    yield ("identifier","ScopedIdentifier",f"Accept literal {prefix!r} followed by hyphen and 1 to {n} lowercase ASCII letters; return unchanged string.",
        f"if not re.fullmatch(r'{prefix}-[a-z]{{1,{n}}}',value): self.fail('invalid identifier',param,ctx)\nreturn value",
        [(f"{prefix}-a",f"{prefix}-a"),(prefix+"-"+"x"*n,prefix+"-"+"x"*n),(prefix+"-"+"x"*(n+1),None),(prefix+"-A",None),("other-a",None),(prefix+"-",None)],(f"{{1,{n}}}","+"))
    yield ("interval","ClosedInterval",f"Accept two ASCII nonnegative integers separated by colon, return (start,end), require {lo} <= start <= end <= {hi}. Reject malformed or out-of-range inputs.",
        f"m=re.fullmatch(r'([0-9]+):([0-9]+)',value)\nif not m: self.fail('invalid interval',param,ctx)\nstart,end=map(int,m.groups())\nif not {lo}<=start<=end<={hi}: self.fail('outside bounds',param,ctx)\nreturn start,end",
        [(f"{lo}:{hi}",(lo,hi)),(f"{lo}:{lo}",(lo,lo)),(f"{hi}:{hi}",(hi,hi)),(f"{hi}:{lo}",None),(f"{lo-1}:{hi}",None),(f"{lo}:{hi+1}",None),("a:b",None)],("start<=end","start>=end"))
def source(c):
    slug,name,rule,body,cases,mutation=c
    return "import re\nfrom .types import ParamType\n\nclass "+name+"(ParamType):\n    name = "+repr(slug)+"\n    def convert(self,value,param,ctx):\n        if not isinstance(value,str): self.fail('expected string',param,ctx)\n"+textwrap.indent(body,"        ")+"\n"
def patch(code, module="feature_types"):
    lines=code.splitlines()
    return f"diff --git a/src/click/{module}.py b/src/click/{module}.py\nnew file mode 100644\n--- /dev/null\n+++ b/src/click/{module}.py\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+x+"\n" for x in lines)
def tests(c):
    _,name,_,_,cases,_=c
    return f"""import click
import pytest
from click.testing import CliRunner
CASES={cases!r}
@pytest.mark.parametrize('raw,expected',CASES,ids=[f'case-{{i:02d}}' for i in range(len(CASES))])
def test_conversion(raw,expected):
    from click.feature_types import {name}
    if expected is None:
        with pytest.raises(click.BadParameter): {name}().convert(raw,None,None)
    else: assert {name}().convert(raw,None,None)==expected
@pytest.mark.parametrize('raw,expected',CASES,ids=[f'case-{{i:02d}}' for i in range(len(CASES))])
def test_cli(raw,expected):
    from click.feature_types import {name}
    @click.command()
    @click.option('--value',type={name}(),required=True)
    def cli(value): click.echo(repr(value))
    result=CliRunner().invoke(cli,['--value',raw])
    if expected is None:
        assert result.exit_code==2
        assert 'Invalid value' in result.output
    else:
        assert result.exit_code==0, result.output
        assert result.output.strip()==repr(expected)
def test_non_string():
    from click.feature_types import {name}
    with pytest.raises(click.BadParameter): {name}().convert(123,None,None)
"""
VERIFIER="""import json, pathlib, subprocess, sys
root=pathlib.Path('/app'); logs=pathlib.Path('/logs/verifier'); logs.mkdir(parents=True,exist_ok=True)
reward=logs/'reward.txt'
reward.unlink(missing_ok=True)
def run(label,args):
    p=subprocess.run(args,cwd=root,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (logs/(label+'.log')).write_text(p.stdout)
    return p.returncode
def reject():
    reward.write_text('0.0'); sys.exit(0)
changed=subprocess.check_output(['git','status','--porcelain','--untracked-files=all'],cwd=root,text=True)
if subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()!='1d038f270701498433cb432f54db89f95f07a845': reject()
if any(not x[3:].startswith('src/click/') or ' -> ' in x for x in changed.splitlines()): reject()
if subprocess.check_output(['git','diff','--name-only','HEAD','--','tests','pyproject.toml'],cwd=root,text=True).strip(): reject()
expected=json.loads(pathlib.Path('/tests/pass_to_pass.json').read_text())
if not expected: sys.exit(2)
if run('collection',[sys.executable,'-m','pytest','--collect-only','-q','tests','-p','no:cacheprovider']): sys.exit(2)
actual=[x for x in (logs/'collection.log').read_text().splitlines() if x.startswith('tests/') and '::' in x]
if sorted(actual)!=sorted(expected): reject()
reg=run('regression',[sys.executable,'-m','pytest','-q','tests','-p','no:cacheprovider'])
if reg not in (0,1): sys.exit(2)
if reg: reject()
ids=json.loads(pathlib.Path('/tests/fail_to_pass.json').read_text())
passed=0
for i,node in enumerate(ids):
    code=run('feature-%02d'%i,[sys.executable,'-m','pytest','-q','/tests/'+node,'-p','no:cacheprovider'])
    if code not in (0,1): sys.exit(2)
    passed+=code==0
reward.write_text(str(passed/len(ids)))
"""
def package(out,c,nodes):
    slug,name,rule=c.slug,c.symbol,c.requirements
    d=out/slug; d.mkdir(parents=True,exist_ok=False)
    write(d/'instruction.md',f"# Add {name} to Click\n\nImplement click.{c.module}.{name} in src/click/{c.module}.py.\n\n{rule}\n\nPreserve all existing behavior. Only change src/click/; no external dependencies.\n")
    write(d/'task.toml',f"""schema_version = "1.4"
[metadata]
repository = "{URL}"
base_commit = "{BASE}"
license = "BSD-3-Clause"
difficulty = "medium"
category = "programming"
tags = ["python","click","feature"]
[agent]
timeout_sec = 600.0
[verifier]
timeout_sec = 600.0
[environment]
build_timeout_sec = 900.0
cpus = 2
memory_mb = 2048
storage_mb = 4096
allow_internet = false
""")
    write(d/'environment/Dockerfile',f"""FROM python:3.12.8-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN git clone {URL} . && git checkout --detach {BASE} && test "$(git rev-parse HEAD)" = "{BASE}"
RUN pip install --no-cache-dir pytest==8.3.5 flit_core==3.12.0 colorama==0.4.6 && pip install --no-build-isolation -e .
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
""")
    write(d/'solution/reference.patch',patch(c.implementation,c.module))
    write(d/'solution/solve.sh',"#!/bin/bash\nset -euo pipefail\ncd /app\ngit apply --check /solution/reference.patch\ngit apply /solution/reference.patch\n")
    write(d/'tests/test_feature.py',test_source(c))
    ids=[f"test_feature.py::test_behavior[case-{i:02d}]" for i in range(len(c.scenarios))]
    write(d/'tests/fail_to_pass.json',json.dumps(ids,indent=2))
    write(d/'tests/pass_to_pass.json',json.dumps(nodes,indent=2))
    write(d/'tests/verify.py',VERIFIER)
    write(d/'tests/test.sh',"#!/bin/bash\nset -euo pipefail\npython /tests/verify.py\n")
    for f in (d/'solution/solve.sh',d/'tests/test.sh'): f.chmod(0o755)
def generate(repo,out,seed):
    repo=repo.resolve(); out=out.resolve()
    if repo==out or repo in out.parents: raise RuntimeError("Output must be outside baseline")
    if run(['git','rev-parse','HEAD'],repo).stdout.strip()!=BASE or run(['git','status','--porcelain'],repo).stdout.strip(): raise RuntimeError("Clean pinned baseline required")
    if run(['git','remote','get-url','origin'],repo).stdout.strip().removesuffix('.git')!=URL.removesuffix('.git'): raise RuntimeError("Unexpected origin")
    tree=ast.parse((repo/'src/click/types.py').read_text())
    if not any(isinstance(x,ast.ClassDef) and x.name=='ParamType' for x in tree.body): raise RuntimeError("Missing extension point")
    anchors={}
    for p in sorted((repo/'src/click').glob('*.py')):
        anchors[p.name]=[n.name for n in ast.parse(p.read_text()).body if isinstance(n,(ast.ClassDef,ast.FunctionDef))]
    for c in contracts(seed):
        if not any(c.anchor in names for names in anchors.values()): raise RuntimeError("Missing API anchor: "+c.anchor)
        if (repo/'src/click'/f'{c.module}.py').exists() or any(c.symbol in names for names in anchors.values()): raise RuntimeError("Existing feature symbol: "+c.symbol)
    baseline=run([sys.executable,'-m','pytest','-q','tests','-p','no:cacheprovider'],repo)
    collection=run([sys.executable,'-m','pytest','--collect-only','-q','tests','-p','no:cacheprovider'],repo)
    nodes=[x for x in collection.stdout.splitlines() if x.startswith('tests/') and '::' in x]
    if not nodes: raise RuntimeError("No regression tests")
    out.mkdir(parents=True,exist_ok=False)
    write(out/'baseline.log',baseline.stdout)
    write(out/'repository_index.json',json.dumps(anchors,indent=2))
    for c in contracts(seed): package(out,c,nodes)
    write(out/'manifest.json',json.dumps(dict(base_commit=BASE,seed=seed,regression_count=len(nodes),status="Harbor validation pending"),indent=2))
def validate(out,evidence):
    if not (out/'manifest.json').exists(): raise RuntimeError("Preview not eligible")
    if not re.search(r'\b0\.25\.\d+\b',run(['harbor','--version']).stdout): raise RuntimeError("Harbor 0.25.x required")
    run(['docker','info']); evidence.mkdir(parents=True,exist_ok=False)
    rows=[]
    for d in sorted(out.iterdir()):
        if not (d/'task.toml').exists(): continue
        for agent in ('nop','oracle'):
            target=evidence/d.name/agent; target.parent.mkdir(parents=True,exist_ok=True)
            p=run(['harbor','run','-p',str(d.resolve()),'-a',agent,'-k','1','-o',str(target.resolve()),'--no-delete','-y'],check=False)
            write(target.parent/(agent+'.log'),p.stdout)
            rewards=[float(f.read_text()) for f in target.rglob('reward.txt')]
            regressions=list(target.rglob('regression.log'))
            healthy=bool(regressions) and all(re.search(r'\b\d+ passed\b',f.read_text()) and not re.search(r'\b\d+ (failed|errors?)\b',f.read_text()) for f in regressions)
            rows.append(dict(task=d.name,agent=agent,rewards=rewards,regression_healthy=healthy,exit_code=p.returncode,accepted=p.returncode==0 and rewards==[0.0 if agent=='nop' else 1.0] and healthy))
            write(evidence/'summary.json',json.dumps(rows,indent=2))
    if len(rows)!=10 or not all(x['accepted'] for x in rows): raise RuntimeError("Validation failed or incomplete")
def main():
    p=argparse.ArgumentParser(); subs=p.add_subparsers(dest='cmd',required=True)
    g=subs.add_parser('generate'); g.add_argument('--repo',type=Path,required=True); g.add_argument('--out',type=Path,required=True); g.add_argument('--seed',type=int,default=42)
    v=subs.add_parser('validate'); v.add_argument('--out',type=Path,required=True); v.add_argument('--evidence',type=Path,required=True)
    q=subs.add_parser('preview'); q.add_argument('--out',type=Path,required=True); q.add_argument('--seed',type=int,default=42)
    a=p.parse_args()
    if a.cmd=='generate': generate(a.repo,a.out,a.seed)
    elif a.cmd=='validate': validate(a.out,a.evidence)
    else:
        a.out.mkdir(parents=True,exist_ok=False)
        for c in contracts(a.seed): package(a.out,c,[])
        write(a.out/'PREVIEW_ONLY.txt','No baseline regression evidence; not eligible for submission.')
if __name__=='__main__': main()
