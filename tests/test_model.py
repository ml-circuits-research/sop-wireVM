import os
import random
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from wirevm import VM, search, toy                                # noqa: E402
from wirevm.kb import MemoryKB                                    # noqa: E402
from wirevm.model import Model                                    # noqa: E402

MENU = ['tool.add', 'tool.sub', 'tool.mul', 'tool.div', 'tool.halt', 'tool.kb-find']
KB_WIRES = {'dozen': 'k.dozen', 'week': 'k.week', 'pair': 'k.pair'}
KB = MemoryKB(toy.KB)


def machine(p):
    vm = VM(kb=KB)
    vm.load(p['sop'])
    return vm


def reference(p, rng):
    vm = machine(p)
    leaves = search.leaves_of(vm, rng)
    return search.compile_trace(search.gold_expression(p['program'], leaves, KB_WIRES), leaves,
                                {i: n for n, i in enumerate(vm.wmem)})


class TheModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = random.Random(2)
        cls.data = toy.dataset(220, 7)
        cls.step, cls.plan = Model(names=MENU, seed=1), Model(names=MENU, plan=True, seed=1)
        for model in (cls.step, cls.plan):
            examples = []
            for p in cls.data[:150]:
                examples += model.examples(machine(p), reference(p, rng)) or []
            model.fit(examples, epochs=8)

    def test_only_legal_calls_are_offered(self):
        vm = machine(self.data[0])
        calls, p = self.step.choices(vm)
        self.assertEqual(calls, vm.candidates(sorted(MENU)))
        self.assertAlmostEqual(float(p.sum()), 1.0, places=5)

    def test_both_ways_learn_problems_they_never_saw(self):
        test = self.data[160:]
        for model in (self.step, self.plan):
            right = sum(search.same_answer(model.solve(machine(p)), p['answer']) for p in test)
            self.assertGreater(right / len(test), 0.7)       # a smoke test of learning; E8 measures it

    def test_a_plan_is_decided_from_the_problem_as_read(self):
        # what the plan model looks at, at step k, is the initial state: the state after any calls is ignored
        p = self.data[1]
        a = machine(p)
        S0 = self.plan.initial_state(a)
        calls, _ = self.plan.choices(a, S0)
        a.step(a.call(calls[0][0], **calls[0][1]))
        S1 = self.plan.initial_state(a)
        self.assertFalse(np.allclose(S0, S1))
        self.assertTrue(np.array_equal(self.plan.state(S1, S0, 1), self.plan.state(S0, S0, 1)))
        self.assertFalse(np.array_equal(self.step.state(S1, S0, 1), self.step.state(S0, S0, 1)))
        with self.assertRaises(ValueError):
            self.plan.choices(a)                                        # past the first step it needs S0

    def test_the_model_file_gives_the_same_choices(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'model.npz')
            self.step.save(path)
            again = Model.load(path)
        vm = machine(self.data[2])
        self.assertTrue(np.allclose(self.step.choices(vm)[1], again.choices(machine(self.data[2]))[1], atol=1e-5))


if __name__ == '__main__':
    unittest.main()
