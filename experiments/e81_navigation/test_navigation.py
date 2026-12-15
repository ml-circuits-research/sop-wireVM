"""CPU smoke checks on pinned training fixtures only. No test answers or original logs."""
import unittest

from archive import fixtures, records
from fit_map import CHECKPOINT
from navigate import begin, effect, explore, features, select
from wirevm import serialize
from wirevm.toolvss import ToolChat


class NavigationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = ToolChat(CHECKPOINT)
        cls.rows, cls.queries, outputs = fixtures()
        cls.bot.surfaces.update({t: dict(sop=s, output=t) for t, s in outputs.items()})
        # An intentionally finite bank avoids any reader calls from exploratory branches.
        cls.bot.kb['certified'] = dict(cls.bot.surfaces)
        train = list(records('catalog'))
        item = train[0]
        cls.sop = cls.queries[item['prompt']]
        cls.visible = [pair.split('/') for pair in item['visible_fields'].split()]
        cls.hidden = [pair.split('/') for pair in train[1]['visible_fields'].split()]

    def root(self, visible):
        self.bot.attach_results(self.rows, visible)
        return begin(self.bot, self.sop, 2, entries=self.bot.entries)

    def test_direct_matches_packaged_and_branches_isolated(self):
        vm = self.root(self.visible)
        before = serialize(vm.circuit()), serialize(vm.ctxt.values())
        paths, counts = explore(self.bot.model, vm)
        self.assertFalse(counts['truncated'])
        self.assertEqual(before, (serialize(vm.circuit()), serialize(vm.ctxt.values())))
        self.assertEqual(vm.proof, {})
        self.assertFalse(vm.halted)
        direct, best, oracle = select(paths, [], ('result', False))
        self.assertIsNotNone(oracle)
        self.assertIs(best, paths[0].vm)
        self.assertTrue(all(p.vm.halted for p in paths))
        self.assertTrue(all(p.vm.ctxt is not vm.ctxt for p in paths))
        self.bot.model.solve(vm, 8)
        self.assertEqual(vm.halted, direct is not None)
        if vm.halted:
            self.assertEqual(serialize(vm.trace), serialize(direct.trace))

    def test_intervention(self):
        source = self.visible[0]
        for offered, disabled, available in [
            (self.visible, 'tool.reuse', True),
            (self.hidden, 'tool.lookup', False),
        ]:
            paths, _ = explore(self.bot.model, self.root(offered), blocked=(disabled,))
            self.assertTrue(all(c.type != disabled for p in paths for c in p.vm.trace))
            self.assertEqual(any(p.vm.proof.get('source') == tuple(source) for p in paths), available)

    def test_target_only_affects_oracle(self):
        root = self.root(self.visible)
        paths, _ = explore(self.bot.model, root)
        rank = {('result', False): 1.0}
        before = select(paths, [rank, rank], ('result', False))
        after = select(paths, [rank, rank], ('unseen', True))
        self.assertEqual(before[:-1], after[:-1])
        self.assertIsNone(after[-1])
        self.assertEqual(effect(before[2]), ('result', False))
        with self.assertRaises(ValueError):
            features(self.bot.model, before[2])

    def test_hidden_observations_do_not_enter_projections(self):
        a = features(self.bot.model, self.root(self.visible))
        b = features(self.bot.model, self.root(self.hidden))
        for first, second in zip(a, b, strict=True):
            self.assertTrue((first == second).all())


if __name__ == '__main__':
    unittest.main()
