"""Needs node and a checkout of soplang-words-lib: set SOPWORLD_ROOT. Skipped otherwise."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from wirevm import VM, search                                     # noqa: E402
from wirevm.tools import checks

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SOPWORLD = os.environ.get('SOPWORLD_ROOT')

FACT1 = ('@w1 syntax.clause form=declarative verb="is" subject=$w2 complement=$w3\n@w2 syntax.nominal head="Ana"\n'
         '@w3 syntax.nominal dependent="the" head="mother"\n@w4 syntax.relation marker="of" from=$w3 to=$w5\n@w5 syntax.nominal head="Dan"')
ASK = ('@w1 syntax.clause form=declarative verb="is" subject=$w2 complement=$w3\n@w2 syntax.nominal head="Dan"\n'
       '@w3 syntax.nominal dependent="the" head="father"\n@w4 syntax.relation marker="of" from=$w3 to=$w5\n@w5 syntax.nominal head="Mia"\n'
       '@w6 syntax.clause form=interrogative verb="is" subject=$w7 complement=$w8\n@w7 syntax.nominal head="Who"\n'
       '@w8 syntax.nominal dependent="the" head="grandparent"\n@w9 syntax.relation marker="of" from=$w8 to=$w10\n@w10 syntax.nominal head="Mia"')


@unittest.skipUnless(SOPWORLD and os.path.exists(os.path.join(SOPWORLD, 'src', 'index.mjs')), 'SOPWORLD_ROOT is not set')
class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from wirevm.tools.engine import SopworldEngine, register_engine
        cls.engine = SopworldEngine(SOPWORLD, os.path.join(ROOT, 'worlds/kin/rules.sop'), [os.path.join(ROOT, 'worlds/kin/words.sop')])
        register_engine('tool.deduce', cls.engine)

    @classmethod
    def tearDownClass(cls):
        cls.engine.close()

    def test_one_call_reads_the_sentences_and_reasons_and_keeps_the_proof(self):
        vm = VM()
        vm.load(FACT1.replace('@w', '@a').replace('$w', '$a') + '\n' + ASK)
        made = vm.step(vm.call('tool.deduce', about='w10'))
        self.assertEqual([str(vm.wmem[i]) for i in made],
                         ['@d1 kin.grandparent who="Ana" of="Mia"', '@d2 kin.parent who="Dan" of="Mia"'])
        proof = vm.proof['d1']
        self.assertEqual(proof['via'], 'grand')
        self.assertEqual([p['via'] for p in proof['from']], ['read', 'read'])            # each parent fact was read from the syntax wires
        vm.step(vm.call('tool.halt', answer='d1'))
        self.assertEqual(vm.answer, 'kin.grandparent who="Ana" of="Mia"')
        self.assertIsNone(checks.fact_fits_question(vm))
        bad = VM()
        bad.load(FACT1.replace('@w', '@a').replace('$w', '$a') + '\n' + ASK)
        bad.step(bad.call('tool.deduce', about='w10'))
        bad.step(bad.call('tool.halt', answer='d2'))
        self.assertEqual(checks.fact_fits_question(bad), 'the fact is not of the kind the question asks for')

    def test_the_proposed_contracts_load_in_sopworld(self):
        import subprocess
        for name in ('narrative', 'decomposition'):
            out = subprocess.run(['node', os.path.join(ROOT, 'tools', 'check-schemas.mjs'), SOPWORLD,
                                  os.path.join(ROOT, 'schemas', 'wirevm.sop'), os.path.join(ROOT, 'schemas', 'proposed', f'{name}.sop'),
                                  '--', os.path.join(ROOT, 'schemas', 'proposed', f'{name}-example.sop')],
                                 capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_a_fact_from_an_earlier_turn_is_found_and_used(self):
        session = {}
        VM(ctxt=session, name='t1').remember(FACT1)                     # turn 1 only states something
        vm = VM(ctxt=session, name='t2')
        vm.load(ASK)                                                     # turn 2 asks; one parent fact is missing here
        self.assertEqual(vm.fork().step(vm.call('tool.deduce', about='w10')), ['d1'])     # alone: only Dan is the father of Mia
        calls = search.find_calls(vm, 'kin.grandparent who="Ana" of="Mia"', ['tool.ctx-find', 'tool.deduce'], 2)
        self.assertEqual([c[0] for c in calls], ['tool.ctx-find', 'tool.deduce', 'tool.halt'])
        for name, params in calls:
            vm.step(vm.call(name, **params))
        self.assertEqual(vm.answer, 'kin.grandparent who="Ana" of="Mia"')
        self.assertIn('t1.w2', [p for step in vm.proof[vm.answer_wire]['from'] for p in step['from']])   # the proof rests on turn 1


if __name__ == '__main__':
    unittest.main()
