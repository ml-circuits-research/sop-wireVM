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
        # why: a call's facts and weights add up to its score
        vm = machine(data[200], kb)
        calls, M = policy.f.featurize(vm)
        scores = policy.w[M].sum(axis=1)
        for k in range(len(calls)):
            facts = policy.explain(vm, *calls[k])
            self.assertAlmostEqual(sum(w for _, _, w in facts), scores[k])
            if calls[k][0] in policy.f.ops:
                self.assertFalse(any(label.endswith(('fact 1', 'fact 2')) for label, _, _ in facts))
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

    def test_the_menu_comes_from_the_schema(self):
        from wirevm.twires import register
        with self.assertRaises(ValueError):                          # code and schema disagree
            register('tool.mul', [('a', 'num'), ('b', 'nominal')], pure=lambda a, b: a * b)
        with self.assertRaises(ValueError):                          # neither declares it
            register('tool.nowhere', None, lambda vm, call: [])
        kb = MemoryKB(toy.KB)
        f = Featurizer()
        for p in toy.dataset(40, 6):
            vm = machine(p, kb)
            for step in range(3):
                calls, _ = f.featurize(vm)
                menu = vm.candidates(f.ops + ['tool.halt', 'tool.kb-find'])
                offered = {(n, tuple(sorted(x.items()))) for n, x in calls}
                allowed = {(n, tuple(sorted(x.items()))) for n, x in menu}
                self.assertLessEqual(offered, allowed)               # the model is offered only calls of the menu
                arithmetic = {c for c in allowed if c[0] in f.ops}
                self.assertEqual({c for c in offered if c[0] in f.ops}, arithmetic)   # and all arithmetic ones
                name, params = calls[step % len(calls)]
                if name != 'tool.halt':
                    vm.step(vm.call(name, **params))

    def test_wires_brought_from_context_are_described(self):
        session = {}
        vm = VM(ctxt=session)
        vm.load('@w1 syntax.clause form=declarative verb="has" subject=$w2 complement=$w3\n'
                '@w2 syntax.nominal head="Ana"\n@w3 syntax.nominal dependent="5" head="boxes"')
        vm.step(vm.call('tool.add', a='q1', b='q1'))
        vm.step(vm.call('tool.halt', answer='r1'))
        later = VM(ctxt=session, name='p2')
        later.load('@w1 syntax.clause form=interrogative verb="have" subject=$w2 complement=$w3\n@w2 syntax.nominal head="Ana"\n'
                   '@w3 syntax.nominal dependent="How" dependent="many" head="boxes"\n@w4 syntax.nominal dependent="3" head="boxes"')
        f = Featurizer(extra=('tool.ctx-find',))
        before, _ = f.featurize(later)
        later.step(later.call('tool.ctx-find', about='w3'))           # brings p1.q1 (5 boxes), p1.r1 (10), their wires
        calls, M = f.featurize(later)
        self.assertEqual(len(calls), M.shape[0])
        self.assertIn(('tool.add', {'a': 'q1', 'b': 'p1.r1'}), calls)
        self.assertIn(('tool.ctx-find', {'about': 'p1.w3'}), calls)   # the earlier nominal can be a parameter too
        self.assertGreater(len(calls), len(before))
        for name, params in calls:
            self.assertIsNone(later.check(later.call(name, **params)))

    def test_abstention(self):
        vm = machine(toy.dataset(1, 5)[0], MemoryKB(toy.KB))
        self.assertIsNone(Policy(Featurizer()).solve(vm, abstain_below=0.5))    # an untrained model is never sure
        self.assertEqual(vm.trace, [])


if __name__ == '__main__':
    unittest.main()
