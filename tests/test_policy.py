import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from wirevm import VM, search, toy                                # noqa: E402
from wirevm.kb import MemoryKB                                    # noqa: E402
from wirevm.policy import Featurizer, Policy                      # noqa: E402

KB_WIRES = {'dozen': 'k.dozen', 'week': 'k.week', 'pair': 'k.pair'}


def machine(p, kb):
    vm = VM(kb=kb)
    vm.load(p['sop'])
    return vm


class Learns(unittest.TestCase):
    def test_trained_on_reference_traces_it_solves_unseen_problems(self):
        kb, rng = MemoryKB(toy.KB), random.Random(4)
        data = toy.dataset(260, 21)
        policy = Policy(Featurizer())
        examples = []
        for p in data[:200]:
            vm = machine(p, kb)
            leaves = search.leaves_of(vm, rng)
            calls = search.compile_trace(search.gold_expression(p['program'], leaves, KB_WIRES), leaves,
                                         {i: n for n, i in enumerate(vm.wmem)})

            def on_step(m, name, params):
                cands, M = policy.f.featurize(m)
                examples.append((M, cands.index((name, params))))
            search.replay(vm, calls, on_step)
        policy.fit(examples)
        right = sum(search.close(policy.solve(machine(p, kb)) or -1.0, p['answer']) for p in data[200:])
        self.assertGreaterEqual(right, 54)                                   # 90% of 60
        # the model file: saved, loaded, the same answers
        with tempfile.TemporaryDirectory() as d:
            policy.save(os.path.join(d, 'model.npz'))
            again = Policy.load(os.path.join(d, 'model.npz'))
        for p in data[200:]:
            self.assertEqual(again.solve(machine(p, kb)), policy.solve(machine(p, kb)))

    def test_every_candidate_is_a_call_the_machine_accepts(self):
        kb = MemoryKB(toy.KB)
        f = Featurizer()
        for p in toy.dataset(20, 5):
            vm = machine(p, kb)
            calls, M = f.featurize(vm)
            self.assertEqual(len(calls), M.shape[0])
            for name, params in calls:
                self.assertIsNone(vm.check(vm.call(name, **params)))

    def test_abstention(self):
        vm = machine(toy.dataset(1, 5)[0], MemoryKB(toy.KB))
        self.assertIsNone(Policy(Featurizer()).solve(vm, abstain_below=0.5))    # an untrained model is never sure
        self.assertEqual(vm.trace, [])


if __name__ == '__main__':
    unittest.main()
