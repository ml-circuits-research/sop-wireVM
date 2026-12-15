"""Closed-world test fixtures. All circuits in these tests were read by rVSS."""
from unittest import TestCase


class Proofs(TestCase):
    @classmethod
    def setUpClass(cls):
        from wirevm.reading import Readings
        from wirevm.tools.ontology import Inference
        cls.engine = Inference()
        cls.read = Readings('rvss').read
        cls.question, = cls.read(['Who owns a mammal?'])
        cls.facts = cls.read(['Mia owns Rex.', 'Dan owns Leo.', 'Rex is a poodle.', 'Leo is a bicycle.'])

    def fresh(self, facts=None):
        from wirevm.tools.proofs import start
        return start(self.engine, self.facts if facts is None else facts, self.question)

    def test_wrong_hint_and_replay(self):
        from wirevm.tools.proofs import discover, certify
        initial = self.fresh()
        for hint in (None, 'Mia', 'Dan', 'invented'):
            m, _, status = discover(initial,hint)
            self.assertEqual(status,'complete')
            self.assertFalse(initial.ctxt or initial.trace)
            vm, _ = certify(self.engine,self.facts,self.question,m.trace)
            self.assertEqual(vm.proof,m.proof)
            self.assertEqual(vm.wmem[vm.answer_wire].get('subject'),'Mia')
            self.assertEqual(len(vm.trace),5)
        self.assertEqual(discover(initial,'Mia',budget=1)[2],'budget')

    def test_swap_and_removal(self):
        from wirevm import Refused
        from wirevm.tools.proofs import discover, replay
        m, _, _ = discover(self.fresh())
        swapped = self.facts[:2]+self.read(['Rex is a bicycle.', 'Leo is a poodle.'])
        with self.assertRaises(Refused):
            replay(self.fresh(swapped), m.trace)
        vm, _, _ = discover(self.fresh(swapped),'Mia')
        self.assertEqual(vm.wmem[vm.answer_wire].get('subject'),'Dan')
        for k in (0,2):
            facts = self.facts[:k]+self.facts[k+1:]
            self.assertEqual(discover(self.fresh(facts),'Mia')[2],'unproved')

    def test_direct_and_ambiguous(self):
        from wirevm import Refused
        from wirevm.tools.proofs import discover, certify
        from wirevm.tools.ontology import OutsideFragment
        direct = self.facts[:2]+self.read(['Rex is a mammal.'])
        m, _, _ = discover(self.fresh(direct))
        self.assertEqual(len(m.trace),3)
        certify(self.engine,direct,self.question,m.trace)
        with self.assertRaises(Refused):
            certify(self.engine,direct+self.read(['Leo is a poodle.']),self.question,m.trace)
        with self.assertRaises(OutsideFragment):
            self.fresh(direct+self.read(['Rex is not a mammal.']))

    def test_no_shortcut_or_literal(self):
        from wirevm import Refused
        from wirevm.sop import STR
        from wirevm.tools.proofs import replay, discover
        initial = self.fresh()
        m, _, _ = discover(initial)
        for wid in ('q','p0','d1'):
            with self.assertRaises(Refused):
                replay(self.fresh(),[m.trace[0],initial.call('tool.halt',answer=wid)])
        m.trace[0].slots.append(('answer', STR,'Mia'))
        with self.assertRaises(Refused):
            replay(self.fresh(),m.trace)

    def test_no_unused_steps(self):
        from wirevm import Refused
        from wirevm.tools.proofs import discover, replay
        m, _, _ = discover(self.fresh())
        extra = self.fresh().call('tool.propose',goal='q',link='p1')
        with self.assertRaisesRegex(Refused,'unused call'):
            replay(self.fresh(),m.trace[:-1]+[extra,m.trace[-1]])

    def test_answers(self):
        from wirevm.tools.answer_match import compare, compose, same_category_answer
        from wirevm.tools.proofs import discover, certify
        m, _, _ = discover(self.fresh())
        vm, evidence = certify(self.engine,self.facts,self.question,m.trace)
        active, passive, short = self.read(['Mia owns Rex.','Rex is owned by Mia.','Mia.'])
        self.assertEqual(compare(active,passive,evidence,self.engine.words),'equivalent_claim')
        self.assertEqual(compare(active,short,evidence,self.engine.words),'same_answer')
        for alt in self.read(['Rex owns Mia.', 'Mia does not own Rex.', 'Dan.']):
            self.assertEqual(compare(active,alt,evidence,self.engine.words),'unverified')
        text = compose(vm,self.question)
        self.assertEqual(text,'Mia owns a mammal.')
        for alt in [text,'Dan owns a mammal.','Mia owns a reptile.','Mia helps a mammal.']:
            self.assertEqual(same_category_answer(short,self.read([alt])[0],evidence,self.engine),alt==text)
        self.assertEqual(compare(active,short,dict(evidence,proofs=[]),self.engine.words),'unverified')
