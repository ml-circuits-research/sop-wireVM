import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from wirevm import VM, toy                                        # noqa: E402
from wirevm.kb import MemoryKB                                    # noqa: E402
from wirevm import search                                         # noqa: E402
from wirevm.twires import load_plugin                             # noqa: E402

CORE = ('tool.add', 'tool.sub', 'tool.mul', 'tool.div')
KB_WIRES = {'dozen': 'k.dozen', 'week': 'k.week', 'pair': 'k.pair'}


def machine(p):
    vm = VM(kb=MemoryKB(toy.KB))
    vm.load(p['sop'])
    return vm


class Discover(unittest.TestCase):
    def test_reference_is_always_among_the_hits_and_replays(self):
        rng = random.Random(3)
        for p in toy.dataset(150, 11):
            vm = machine(p)
            leaves = search.leaves_of(vm, rng)
            hits = search.discover(leaves, p['answer'], 3, search.computing(CORE))
            gold = search.gold_expression(p['program'], leaves, KB_WIRES)
            fp = search.fingerprint(gold, leaves)
            self.assertIn(fp, [h[1] for h in hits], p['text'])
            order = {i: n for n, i in enumerate(vm.wmem)}
            search.replay(vm, search.compile_trace(gold, leaves, order))
            self.assertTrue(vm.halted)
            self.assertAlmostEqual(vm.answer, p['answer'])

    def test_twin_removes_shortcuts(self):
        # 12 / 60 * 50 = 10, but so is 60 - 50 (GSM8K: "$12 an hour ... 50 minutes")
        leaves = [('q1', 12.0, 1234577, None), ('q2', 60.0, 99991234567, None), ('q3', 50.0, 31415926535, None)]
        hits = search.discover(leaves, 10.0, 2, search.computing(CORE))
        rng = random.Random(0)
        self.assertEqual(search.select(hits, leaves, 'answer', rng)[2], ('tool.sub', ('leaf', 1), ('leaf', 2)))
        twin = ([18.0, 60.0, 40.0], 12.0)
        chosen = search.select(hits, leaves, 'twin', rng, twins=[twin])
        self.assertAlmostEqual(search.evaluate(chosen[2], twin[0]), 12.0)
        gold = ('tool.mul', ('tool.div', ('leaf', 0), ('leaf', 1)), ('leaf', 2))
        self.assertEqual(chosen[1], search.fingerprint(gold, leaves))
        # the worked solution's values (0.2, then 10) or its steps lead to the same function
        self.assertEqual(search.fingerprint(search.by_waypoints(leaves, [0.2, 10.0], rng, search.computing(CORE)), leaves), chosen[1])
        steps = search.ordered_steps(gold, [12.0, 60.0, 50.0])
        self.assertEqual(steps, [('tool.div', 12.0, 60.0), ('tool.mul', 0.2, 50.0)])
        self.assertEqual(search.by_steps(leaves, steps, rng), gold)

    def test_a_plugin_twire_enters_the_search(self):
        leaves = [('q1', 20.0, 1234577, None), ('q2', 50.0, 99991234567, None)]
        self.assertEqual(search.discover(leaves, 10.0, 1, search.computing(CORE)), [])
        load_plugin('wirevm.tools.percent')
        hits = search.discover(leaves, 10.0, 1)
        self.assertEqual([h[2][0] for h in hits], ['tool.pct'])


if __name__ == '__main__':
    unittest.main()
