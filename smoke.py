"""Independently exercise missing, correct and deliberately faulty solutions."""
import json, shutil, sys, tempfile
from pathlib import Path
import click
from factory import contracts,run,write
from feature_catalog import test_source
def main():
    out=Path('local_evidence');out.mkdir(exist_ok=True)
    rows=[]
    for c in contracts(42):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);shutil.copytree(Path(click.__file__).parent,root/'click',ignore=shutil.ignore_patterns('__pycache__'))
            write(root/'test_feature.py',test_source(c))
            variants=[('nop',None),('oracle',c.implementation)]+[(f'mutant-{i+1}',c.implementation.replace(*m)) for i,m in enumerate(c.mutations)]
            codes={}
            for mode,code in variants:
                if code is not None: write(root/'click'/f'{c.module}.py',code)
                p=run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider','test_feature.py'],root,check=False)
                write(out/c.slug/(mode+'.log'),p.stdout);codes[mode]=p.returncode
            rows.append(dict(task=c.slug,feature_count=len(c.scenarios),exit_codes=codes,accepted=all(v==(0 if k=='oracle' else 1) for k,v in codes.items())))
    write(out/'summary.json',json.dumps(rows,indent=2))
    if not all(x['accepted'] for x in rows): raise RuntimeError('Semantic checks failed')
if __name__=='__main__': main()
