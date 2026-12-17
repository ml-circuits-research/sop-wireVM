"""Keep the tool vocabulary in declared catalogs."""
from pathlib import Path
import csv
import runpy
import unittest

ROOT=Path(__file__).resolve().parents[1]
inventory=runpy.run_path(str(ROOT/'tools/check-collections.py'))


class LanguageCore(unittest.TestCase):
    def test_no_new_grounding_word_lists(self):
        self.assertEqual(inventory['audit'](),[])
        for source in ("x={'red','blue'}","x=['red','blue']","x='red blue'.split()",
                       "x={'red':0,'blue':1}","x='second-list.csv'","x=r'green|blue'"):
            self.assertTrue(list(inventory['python_literals'](source)),source)

    def test_unattributed_legacy_language_is_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'lexicon.csv'
            path.write_text('class,values\nnegative,sad terrible\n')
            self.assertTrue(inventory['lexicon_errors'](path))

    def test_drawing_inventory(self):
        catalog=ROOT/'worlds/drawing/catalog.csv'
        self.assertEqual(list(catalog.parent.glob('*.csv')),[catalog])
        with catalog.open() as stream:
            entries=list(csv.DictReader(stream))
        self.assertEqual({r['kind'] for r in entries},
                         {'size','style','shape','operation','property','position','question'})
        self.assertEqual(len(entries),len({(r['kind'],r['key']) for r in entries}))
        for entry in entries:
            self.assertTrue(all(entry.values()))
        from wirevm.tools.drawing_scene import CAT,INK
        self.assertEqual(INK['gray'],INK['grey'])
        self.assertTrue(CAT['colour'].items()<=INK.items())
        self.assertEqual(len(INK),18)
        with (ROOT/'worlds/dialogue/lexicon.csv').open() as f:
            self.assertTrue({'speaker','listener'}.isdisjoint(r['class'] for r in csv.DictReader(f)))

    def test_reason_alone_cannot_authorise_a_vocabulary(self):
        allowed=inventory['symbols']()
        for name in ('browser/editor-wires.mjs','wirevm/tools/dialogue.py',
                     'experiments/editor/clients.py','experiments/editor/references/sessions.py'):
            for category in ('help','scenario','columns','protocol','operation','check'):
                self.assertFalse(inventory['admissible'](name,['red','blue'],category,allowed),(name,category))
        self.assertTrue(list(inventory['python_literals']("x={1:'yes',2:'no'}")))
