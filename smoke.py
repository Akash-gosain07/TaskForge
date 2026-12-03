"""Run each contract on baseline, oracle and mutated source in a temporary package."""
import json, shutil, sys, tempfile
from pathlib import Path
import click
from factory import contracts,source,tests,run,write
def main():
    out=Path('local_evidence'); out.mkdir(exist_ok=True)
    rows=[]
    for c in contracts(42):
        slug,name,_,_,cases,mutation=c
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); shutil.copytree(Path(click.__file__).parent,root/'click',ignore=shutil.ignore_patterns('__pycache__'))
            write(root/'test_feature.py',tests(c))
            codes={}
            for mode in ('nop','oracle','mutant'):
                if mode!='nop':
                    code=source(c)
                    if mode=='mutant': code=code.replace(*mutation)
                    write(root/'click/feature_types.py',code)
                p=run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider','test_feature.py'],root,check=False)
                write(out/slug/(mode+'.log'),p.stdout); codes[mode]=p.returncode
            rows.append(dict(task=slug,feature_count=2*len(cases)+1,exit_codes=codes,accepted=codes==dict(nop=1,oracle=0,mutant=1)))
    write(out/'summary.json',json.dumps(rows,indent=2))
    if not all(x['accepted'] for x in rows): raise RuntimeError('Semantic checks failed')
if __name__=='__main__': main()
