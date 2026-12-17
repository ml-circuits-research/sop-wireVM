"""Enumerate literal collections in active providers and editor preparation code.

The review ledger records occurrences. A separate closed provider vocabulary
controls admissibility even if an occurrence is added to that ledger. Computed
strings and semantic intent still require code review.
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
            if isinstance(node,ast.Dict):
                bindings=[v.value for v in node.values if string(v)]
                if len(bindings)>1:yield node.lineno,bindings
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
    for folder in ('wirevm/tools','experiments/editor','experiments/schema_tools','tools/capabilities','browser','demo/ui'):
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


def provider(name):
    return name.startswith(('wirevm/tools/','browser/','experiments/schema_tools/','tools/capabilities/')) or name=='tools/session-runtime.mjs'


def generator(name):
    return name in {'experiments/editor/'+p for p in (
        'clients.py','revision_clients.py','references/sessions.py','dialogue/scenarios.py',
        'dialogue/compile.py','web.py')}


def symbols():
    result={}
    with (ROOT/'tests/provider-identifiers.csv').open() as source:
        for item in csv.DictReader(source):
            key=item['source']
            if not (provider(key) or generator(key)) or key in result or not item['meaning'].strip():
                raise ValueError('Invalid provider vocabulary '+key)
            result[key]=set(json.loads(item['symbols']))
    return result


def admissible(source,terms,category,allowed):
    if provider(source):
        if category=='help':
            return source=='browser/editor-guide.mjs'
        if category!='protocol':return False
        # Slot names, dispatch IDs and typed constants are specific to their provider.
        return set(terms)<=allowed.get(source,set())
    if generator(source) and not set(terms)<=allowed.get(source,set()):return False
    if category in ('protocol','help'):return False
    if category=='weak-label':return source=='experiments/editor/web.py'
    if category=='presentation':return source.startswith('demo/ui/')
    if category=='scenario':return source.startswith('experiments/editor/')
    if category in ('columns','artifact','operation','check'):
        return source.startswith('experiments/editor/') and not any(
            ' ' in word and word.endswith(('?','!','.'))
            for word in terms)
    return False


def lexicon_errors(path):
    errors=[]
    with path.open() as source:
        rows=list(csv.DictReader(source))
    seen=set()
    for row in rows:
        if (not row.get('class') or row['class'] in seen or not row.get('values','').strip()
            or row.get('scope')!='legacy-dialogue'
            or not re.fullmatch(r'manual:[a-f0-9]{8,40}:worlds/dialogue/lexicon[.]csv',row.get('source') or '')):
            errors.append(f'Unattributed, duplicate or unscoped lexical data in {path}')
        seen.add(row.get('class'))
    if not rows:errors.append('Empty lexicon '+str(path))
    return errors


def audit():
    allowed=symbols()
    known=Counter()
    with INVENTORY.open() as csv_file:
        for r in csv.DictReader(csv_file):
            if not r['reason'].strip():raise ValueError('Missing reason for '+r['terms'])
            if not admissible(r['source'],json.loads(r['terms']),r['class'],allowed):
                raise ValueError('Undeclared language or misclassified collection in '+r['source']+' '+r['terms'])
            known[r['source'],r['terms']]+=1
    errors=lexicon_errors(ROOT/'worlds/dialogue/lexicon.csv')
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
