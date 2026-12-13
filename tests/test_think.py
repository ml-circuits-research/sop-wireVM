import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from wirevm import VM, search, think, toy                         # noqa: E402
from wirevm import twires
from wirevm.tools import checks
from wirevm.kb import MemoryKB                                    # noqa: E402
from wirevm.policy import Featurizer, Policy                      # noqa: E402

KB_WIRES = {'dozen': 'k.dozen', 'week': 'k.week', 'pair': 'k.pair'}
SOP = ('@w1 syntax.clause form=declarative verb="has" subject=$w2 complement=$w3\n@w2 syntax.nominal head="Ana"\n'
       '@w3 syntax.nominal dependent="8" head="boxes"\n'
       '@w4 syntax.clause form=declarative verb="holds" subject=$w5 complement=$w6\n@w5 syntax.nominal dependent="Each" head="box"\n'
       '@w6 syntax.nominal dependent="13" head="pencils"\n'
       '@w7 syntax.clause form=interrogative auxiliary="does" verb="have" subject=$w9 complement=$w8\n'
       '@w8 syntax.nominal dependent="How" dependent="many" head="pencils"\n@w9 syntax.nominal head="Ana"')


def run(calls, ctxt=None):
    vm = VM(ctxt=ctxt if ctxt is not None else {})
    vm.load(SOP)
    for name, params in calls:
        vm.step(vm.call(name, **params))
    return vm


class Checks(unittest.TestCase):
    def test_each_check_names_what_is_wrong(self):
        good = run([('tool.mul', {'a': 'q1', 'b': 'q2'}), ('tool.halt', {'answer': 'r1'})])
        self.assertEqual([c(good) for c in twires.CHECKS], [None] * len(twires.CHECKS))
        self.assertEqual(checks.units_agree(run([('tool.sub', {'a': 'q2', 'b': 'q1'}), ('tool.halt', {'answer': 'r1'})])), 'tool.sub of pencils and boxes')
        self.assertEqual(checks.count_is_whole(run([('tool.sub', {'a': 'q1', 'b': 'q2'}), ('tool.halt', {'answer': 'r1'})])), 'a negative count')
        self.assertEqual(checks.count_is_whole(run([('tool.div', {'a': 'q2', 'b': 'q1'}), ('tool.halt', {'answer': 'r1'})])), 'a count that is not whole')
        self.assertEqual(checks.answer_unit_fits(run([('tool.add', {'a': 'q1', 'b': 'q1'}), ('tool.halt', {'answer': 'r1'})])),
                         'the answer counts boxes, the question asks for pencils')
        self.assertEqual(checks.answer_is_computed_or_found(run([('tool.halt', {'answer': 'q2'})])), 'the answer is a number of the text')

    def test_decide_votes_among_runs_that_pass_and_respects_what_is_in_force(self):
        right = think.Run(run([('tool.mul', {'a': 'q1', 'b': 'q2'}), ('tool.halt', {'answer': 'r1'})]), -0.7)
        wrong = think.Run(run([('tool.sub', {'a': 'q2', 'b': 'q1'}), ('tool.halt', {'answer': 'r1'})]), -0.1)
        d = think.decide([wrong, right])
        self.assertEqual(d.answer, 104)                                  # the likelier run mixed units and is out
        self.assertEqual(wrong.reasons, ['tool.sub of pencils and boxes'])
        self.assertAlmostEqual(d.support, 0.354, places=2)
        self.assertIsNone(think.decide([wrong, right], min_support=0.5).answer)      # too little support: abstain
        # a limit stated earlier in the session is in force for this problem
        session = {}
        VM(ctxt=session, name='t1').remember('@c1 vm.bound unit="pencils" maximum=100')
        limited = think.Run(run([('tool.mul', {'a': 'q1', 'b': 'q2'}), ('tool.halt', {'answer': 'r1'})], session), -0.7)
        d = think.decide([limited])
        self.assertIsNone(d.answer)
        self.assertEqual(limited.reasons, ['above the limit of 100 in force'])

    def test_what_thinking_is_sure_of_is_right_more_often_and_can_be_consolidated(self):
        kb, rng = MemoryKB(toy.KB), random.Random(4)
        data = toy.dataset(300, 31)
        policy = Policy(Featurizer())
        examples = []
        for p in data[:40]:                                              # few examples: a weak model
            vm = VM(kb=kb)
            vm.load(p['sop'])
            leaves = search.leaves_of(vm, rng)
            calls = search.compile_trace(search.gold_expression(p['program'], leaves, KB_WIRES), leaves, {i: n for n, i in enumerate(vm.wmem)})

            def on_step(m, name, params):
                cands, M = policy.f.featurize(m)
                examples.append((M, cands.index((name, params))))
            search.replay(vm, calls, on_step)
        policy.fit(examples)

        def machine(p):
            vm = VM(kb=kb)
            vm.load(p['sop'])
            return vm
        first = slow = sure = sure_right = 0
        kept = []
        test = data[100:]
        for p in test:
            first += search.same_answer(policy.solve(machine(p)), p['answer'])
            d = think.think(policy, machine(p))
            slow += search.same_answer(d.answer, p['answer'])
            if d.answer is not None and d.support >= 0.8:
                sure += 1
                sure_right += search.same_answer(d.answer, p['answer'])
                kept.append(think.consolidate(d, lambda p=p: machine(p), policy.f))
        self.assertGreaterEqual(slow, first)                             # thinking does not solve fewer problems
        self.assertGreater(sure_right / sure, first / len(test) + 0.05)  # what it is sure of is right more often
        self.assertGreater(sure, len(test) // 2)                         # and it is sure of most problems
        self.assertTrue(all(kept))                                       # every sure decision became training examples


if __name__ == '__main__':
    unittest.main()
