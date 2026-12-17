"""Enumerate literal collections in active providers and editor preparation code.

This is a review aid. It cannot find all possible computed vocabulary or classify
the semantics of a literal. It must never grant an exemption to an entire file.
"""
import ast
from collections import Counter
import csv
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
INVENTORY=ROOT/'tests/tool-collections.csv'


def python_literals(text):
    for node in ast.walk(ast.parse(text)):
        def string(x):
            return isinstance(x,ast.Constant) and isinstance(x.value,str)
        if isinstance(node,(ast.List,ast.Tuple,ast.Set,ast.Dict)):
            values=node.keys if isinstance(node,ast.Dict) else node.elts
            terms=[v.value for v in values if string(v)]
            if len(terms)>1:yield node.lineno,terms
        elif isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
            v=node.func.value
            if node.func.attr=='split' and string(v) and v.value.strip():
                yield node.lineno,[v.value,'split']
        elif string(node):
            if re.search(r'[a-zA-Z]{2,}\|[a-zA-Z]{2,}',node.value):
                yield node.lineno,[node.value,'pattern']
            elif node.value.endswith(('.csv','.txt','.tsv')):
                yield node.lineno,[node.value,'file']


def collect():
    js=['tools/session-runtime.mjs']
    for folder in ('wirevm/tools','experiments/editor','browser','demo/ui'):
        for f in sorted((ROOT/folder).rglob('*')):
            name=f.relative_to(ROOT).as_posix()
            if f.suffix=='.py':
                for line,terms in python_literals(f.read_text()):
                    yield name,line,terms
            elif f.suffix=='.mjs' and name not in ('browser/effect-profile.mjs','browser/state-profile.mjs','browser/gesture-profile.mjs'):
                js.append(name)
    scan=subprocess.check_output(['node','tools/literal-inventory.mjs',*js],cwd=ROOT)
    for name,entries in json.loads(scan).items():
        for line,terms in entries:yield name,line,terms


def audit():
    known=Counter()
    with INVENTORY.open() as csv_file:
        for r in csv.DictReader(csv_file):
            if not r['reason'].strip():raise ValueError('Missing reason for '+r['terms'])
            known[r['source'],r['terms']]+=1
    errors=[]
    for name,line,terms in collect():
        row=name,json.dumps(terms,ensure_ascii=False,separators=(',',':'))
        if not known[row]:
            errors.append(f'{name} line {line} requires review {terms}')
        else:known[row]-=1
    errors.extend(f'Remove stale entry {row}' for row,n in known.items() if n)
    return errors


if __name__=='__main__':
    if sys.argv[1:]==['--list']:
        for name,line,terms in collect():print(name,line,terms)
    else:
        errors=audit()
        if errors:raise SystemExit('\n'.join(errors))
