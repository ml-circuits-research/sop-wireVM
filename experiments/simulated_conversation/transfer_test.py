"""Cross-check against the preceding generators and the archived training sources."""
import csv
import gzip
import unittest

from board_goals import DATA, generate as boards
from goals import generate as original
from transfer_goals import KEYS, configuration, digest, generate, inventory, manifest
from variety import varied


class TransferTests(unittest.TestCase):
    def test_no_identity_reuse_across_earlier_objectives(self):
        # Explicitly bounded, so future transfer evaluation modules cannot
        # accidentally become a training input or exclusion source here.
        prior = set()
        for variant in ('sol','recheck-sol','recheck-terra','replication','variety'):
            root = DATA.parent/f'simulated-conversation-human-terra-{variant}-v1'
            parts = sorted((root/'objectives').glob('*.csv.gz'))
            self.assertTrue(parts,root)
            for part in parts:
                with gzip.open(part,'rt',encoding='utf-8') as stream:
                    for row in csv.DictReader(stream):
                        prior.update(row[k].casefold() for k in ('item','value','update'))
        source, _, _ = inventory()
        held = {v.casefold() for k in KEYS for v in source[k]}
        self.assertEqual(held & prior,set())

    def test_configurations_differ_even_after_removing_identities(self):
        # Each earlier design has a fixed cycle. Compare structures over
        # several cycles to exercise optional fields and random arrow directions.
        old = {digest(configuration(goal)) for design in (original,varied,boards)
               for goal in design('offline-training',120)}
        seed,count = 'offline-evaluation',160
        report = manifest(seed,count)
        new = {r['configuration_sha256'] for r in report['sessions']}
        self.assertEqual(old & new,set())
        goals = list(generate(seed,count))
        self.assertEqual(report['goals_sha256'],digest(goals))
        self.assertEqual(report['configuration_sha256'],digest([configuration(g) for g in goals]))
        self.assertEqual([r['goal_sha256'] for r in report['sessions']],[digest(g) for g in goals])
        self.assertEqual(report['overlap'],[])


if __name__=='__main__':
    unittest.main()
