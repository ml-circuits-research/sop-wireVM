import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from wirevm import VM, parse                                       # noqa: E402
from wirevm.kb import SqliteKB                                     # noqa: E402


class SkwImport(unittest.TestCase):
    def test_mapping_driven_import(self):
        with tempfile.TemporaryDirectory() as d:
            out, db = os.path.join(d, 'k.sop'), os.path.join(d, 'k.sqlite')
            run = subprocess.run([sys.executable, '-m', 'wirevm.importers.skw', os.path.join(ROOT, 'tests', 'fixtures', 'skw'),
                                  os.path.join(ROOT, 'schemas', 'import', 'skw-numbers.sop'), out, '--sqlite', db],
                                 cwd=ROOT, capture_output=True, text=True, timeout=60)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn('"skipped": 2', run.stdout)                  # "lots" has no value; kelvin has an offset
            got = {(w.get('word'), w.get('value'), w.get('unit'), w.get('from')) for w in parse(open(out).read())}
            self.assertEqual(got, {
                ('dozen', '12', None, 'w.lang.en.number.group.dozen'),
                ('half', '0.5', None, 'w.lang.en.number.fraction.half'),
                ('week', '7', 'day', 'k.time.duration.week'),
                ('month', '4', 'week', 'k.time.duration.month.week'),
                ('foot', '12', 'inch', 'k.units.unit.foot'),
                ('inch', '12', 'inch per foot', 'k.units.unit.foot'),
            })
            kb = SqliteKB(db)
            vm = VM(kb=kb)
            vm.load('@w1 syntax.nominal dependent="3" dependent="dozens" head="eggs"')
            vm.step(vm.call('tool.kb-find', about='w1'))
            brought = [w for w in vm.wmem.values() if w.type == 'k.number']
            self.assertEqual([w.get('word') for w in brought], ['dozen'])
            vm.step(vm.call('tool.mul', a='q1', b=brought[0].id))
            self.assertEqual(vm.value('r1'), 36)
            kb.db.close()


if __name__ == '__main__':
    unittest.main()
