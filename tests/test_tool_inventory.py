"""Keep the tool vocabulary in declared catalogs."""
import ast
from collections import Counter
import csv
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
# Existing literal collections outside this policy are recorded by content, never by line.
BASELINE = ROOT/'tests'/'legacy_collections.sha256'


def suspicious(body):
    for node in ast.walk(ast.parse(body)):
        if isinstance(node,(ast.List,ast.Tuple,ast.Set,ast.Dict)):
            values = node.keys if isinstance(node,ast.Dict) else node.elts
            terms = [v.value for v in values if isinstance(v,ast.Constant) and isinstance(v.value,str)]
            if len(terms)>1 and set(terms) not in ({'True','False'},{'@call','@result'}):
                yield node
        elif isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
            v = node.func.value
            if node.func.attr=='split' and isinstance(v,ast.Constant) and isinstance(v.value,str) and v.value.strip():
                yield node
        elif isinstance(node,ast.Constant) and isinstance(node.value,str):
            if node.value.endswith(('.csv','.txt','.tsv')) and Path(node.value).name!="language-core.csv":
                yield node


def findings():
    for name in sorted((ROOT/'wirevm/tools').rglob('*.py')):
        for node in suspicious(name.read_text()):
            # Drawing enumerations and tool descriptions have a single declared inventory.
            if (name==ROOT/'wirevm/tools/drawing_scene.py' and isinstance(node,ast.Constant)
                    and node.value=='worlds/drawing/catalog.csv'):
                continue
            # Do not exempt an entire legacy file from checking future additions.
            digest = hashlib.sha256(ast.dump(node).encode()).hexdigest()
            yield name.relative_to(ROOT).as_posix(),digest,node.lineno


class LanguageCore(unittest.TestCase):
    def test_no_new_grounding_word_lists(self):
        known = Counter(BASELINE.read_text().splitlines())
        for path,digest,line in findings():
            key = f'{path} {digest}'
            self.assertTrue(known[key]>0,
                            f'Check undeclared vocabulary at {path} line {line}')
            known[key] -= 1
        for source in ("x={'red','blue'}","x=['red','blue']","x='red blue'.split()",
                       "x={'red':0,'blue':1}","x='second-list.csv'"):
            self.assertTrue(list(suspicious(source)),source)

    def test_drawing_inventory(self):
        catalog=ROOT/'worlds/drawing/catalog.csv'
        self.assertEqual(list(catalog.parent.glob('*.csv')),[catalog])
        with catalog.open() as stream:
            entries=list(csv.DictReader(stream))
        self.assertEqual({r['kind'] for r in entries},
                         {'colour','size','style','shape','operation','property','position','question'})
        self.assertEqual(len(entries),len({(r['kind'],r['key']) for r in entries}))
        for entry in entries:
            self.assertTrue(all(entry.values()))
