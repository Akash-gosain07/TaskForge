"""Independently exercise missing, correct and deliberately faulty solutions."""
import argparse, json, shutil, sys, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
import click
from factory import contracts,run,write
from feature_catalog import test_source
def main():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=42);p.add_argument('--out',type=Path,default=Path('local_evidence'));a=p.parse_args()
    out=a.out;out.mkdir(parents=True,exist_ok=False)
    rows=[]
    for c in contracts(a.seed):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);shutil.copytree(Path(click.__file__).parent,root/'click',ignore=shutil.ignore_patterns('__pycache__'))
            write(root/'test_feature.py',test_source(c))
            variants=[('nop',None),('oracle',c.implementation)]+[(f'mutant-{i+1}',c.implementation.replace(*m)) for i,m in enumerate(c.mutations)]
            codes={};details={}
            for mode,code in variants:
                if code is not None: write(root/'click'/f'{c.module}.py',code)
                xml=root/'results.xml';xml.unlink(missing_ok=True)
                p=run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider','--junitxml',str(xml),'test_feature.py'],root,check=False)
                write(out/c.slug/(mode+'.log'),p.stdout);codes[mode]=p.returncode
                if not xml.exists(): raise RuntimeError('Missing pytest evidence')
                tree=ET.parse(xml);cases=tree.findall('.//testcase')
                failures=[x.attrib['name'] for x in cases if x.find('failure') is not None]
                errors=[x.attrib['name'] for x in cases if x.find('error') is not None]
                details[mode]=dict(total=len(cases),failures=failures,errors=errors)
                write(out/c.slug/(mode+'.xml'),xml.read_text())
            expected=len(c.scenarios)+(c.slug=='delimited')
            accepted=all(v==(0 if k=='oracle' else 1) for k,v in codes.items()) and all(x['total']==expected and not x['errors'] and (len(x['failures'])==expected if k=='nop' else len(x['failures'])==0 if k=='oracle' else bool(x['failures'])) for k,x in details.items())
            rows.append(dict(task=c.slug,feature_count=expected,seed=a.seed,exit_codes=codes,details=details,accepted=accepted))
    write(out/'summary.json',json.dumps(rows,indent=2))
    if not all(x['accepted'] for x in rows): raise RuntimeError('Semantic checks failed')
if __name__=='__main__': main()
