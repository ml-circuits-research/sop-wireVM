"""Audit the published review snapshot even when the sibling corpus is absent."""
import csv
import json
from pathlib import Path
import unittest

HERE=Path(__file__).parent


def indexed(name):
    with (HERE/'results'/name).open(encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    result={r['case']:r for r in rows}
    if len(result)!=len(rows):raise ValueError('Duplicate case')
    return result


class ExtendedCoverage(unittest.TestCase):
    def test_contracts_and_training(self):
        ops=indexed('operations.csv')
        self.assertEqual(len(ops),95)
        for ext in json.loads((HERE.parent/'expanded/extensions.json').read_text()):
            for op in ext['ops']:
                for split in ('train','dev','test'):
                    self.assertGreater(int(ops[op][split]),0,(op,split))

    def test_sessions_and_partitions(self):
        groups=indexed('extended.csv')
        ledger=json.loads((HERE/'results/extended.json').read_text())
        for part in ('train','dev','test'):
            for source,meta in ledger.items():
                cases=[r for key,r in groups.items() if key.startswith(source+'/') and key!=source+'/all']
                self.assertEqual(sum(int(r[part]) for r in cases),meta['targets'][part])
                self.assertEqual(int(groups[source+'/all'][part]),meta['targets'][part])
            self.assertEqual(sum(int(groups[f'after-detour/{gap}'][part]) for gap in range(4)),
                             int(groups['questions/all'][part+'_sessions']))
        self.assertEqual(int(groups['multipart/continued']['test']),0)
