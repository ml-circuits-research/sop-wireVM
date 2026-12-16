"""The hand vocabulary for argument interpretation has one declared data source."""
import ast
from collections import Counter
import csv
import hashlib
from pathlib import Path
import unittest

from wirevm.tools.language_core import ARGUMENT,ENTRY,ROWS,TABLE,inventory

ROOT = Path(__file__).resolve().parents[1]
LIVE = {'language_core','argument_sources','entry_evidence','entry_lexicon','contract_grounding',
        'shared_names','joint_transition','operation_path','projected_turn'}
# Existing literal collections outside this policy are recorded by content, never by line.
BASELINE = ROOT/'tests'/'legacy_collections.sha256'
LEGACY_DATA = set('affect argument-roles constraints event-questions event-roles frames inference lexicon limits '
                  'persona question-roles references scope session verb-forms verdict viewpoint'.split())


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
            if node.value.endswith(('.csv','.txt','.tsv')) and Path(node.value).name!=TABLE.name:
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
            self.assertTrue(Path(path).stem not in LIVE and known[key]>0,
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

    def test_single_declared_inventory(self):
        for item in TABLE.parent.rglob('*.csv'):
            if item!=TABLE and item.stem not in LEGACY_DATA:
                with item.open() as stream:
                    header = set(next(csv.reader(stream)))
                self.assertFalse(header & {'terms','values','tokens','phrases','words','forms'},str(item))
        for row in ROWS:
            self.assertIn(row['scope'],('closed','open','service','compound'))
            self.assertTrue(row['terms'].strip())
        self.assertFalse(set(inventory(scopes={'closed'})['lower']))
        self.assertFalse(set(inventory(scopes={'closed'})['upper']))

    def test_published_evidence_can_be_reconstructed(self):
        import json
        for part,path in [(ARGUMENT,'argument_sources/sources'),(ENTRY,'grounded_entry/table')]:
            ref = json.loads((ROOT/'experiments'/(path+'.json')).read_bytes())
            self.assertEqual(hashlib.sha256(part.read_bytes()).hexdigest(),ref['language'])

    def test_empty_calendar_phrases_do_not_match_or_stall(self):
        from datetime import date
        from unittest.mock import patch
        from wirevm.tools.entry_evidence import WORD,dates
        with patch.dict(WORD,inventory(scopes=set())):
            self.assertEqual(list(dates(('nothing','tomorrow'),date(2020,1,1))),[])
            self.assertEqual(list(dates(('monday',),date(2020,1,1))),[(0,1,'2020-01-06')])
