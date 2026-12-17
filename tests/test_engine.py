"""Needs node. The engine is the in-repository sopworld/ (SOPWORLD_ROOT selects another checkout). Skipped without it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from wirevm import VM, search                                     # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SOPWORLD = os.environ.get('SOPWORLD_ROOT') or os.path.join(ROOT, 'sopworld')

FACT1 = ('@w1 syntax.clause form=declarative verb="is" subject=$w2 complement=$w3\n@w2 syntax.nominal head="Ana"\n'
         '@w3 syntax.nominal dependent="the" head="mother"\n@w4 syntax.relation marker="of" from=$w3 to=$w5\n@w5 syntax.nominal head="Dan"')
QUESTION = ('@w1 syntax.clause form=interrogative verb="is" subject=$w2 complement=$w3\n@w2 syntax.nominal head="Who"\n'
            '@w3 syntax.nominal dependent="the" head="grandparent"\n@w4 syntax.relation marker="of" from=$w3 to=$w5\n@w5 syntax.nominal head="Mia"')
ASK = ('@w1 syntax.clause form=declarative verb="is" subject=$w2 complement=$w3\n@w2 syntax.nominal head="Dan"\n'
       '@w3 syntax.nominal dependent="the" head="father"\n@w4 syntax.relation marker="of" from=$w3 to=$w5\n@w5 syntax.nominal head="Mia"\n'
       '@w6 syntax.clause form=interrogative verb="is" subject=$w7 complement=$w8\n@w7 syntax.nominal head="Who"\n'
       '@w8 syntax.nominal dependent="the" head="grandparent"\n@w9 syntax.relation marker="of" from=$w8 to=$w10\n@w10 syntax.nominal head="Mia"')


@unittest.skipUnless(SOPWORLD and os.path.exists(os.path.join(SOPWORLD, 'src', 'index.mjs')), 'no sopworld engine (sopworld/ or SOPWORLD_ROOT)')
class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from wirevm.tools.engine import SopworldEngine, register_engine
        cls.engine = SopworldEngine(SOPWORLD, os.path.join(ROOT, 'worlds/kin/rules.sop'), [os.path.join(ROOT, 'worlds/kin/words.sop')])
        register_engine('tool.deduce', cls.engine)

    @classmethod
    def tearDownClass(cls):
        cls.engine.close()

    def test_one_call_reasons_over_facts_given_as_wires_and_keeps_the_proof(self):
        # the facts come as wires, not read from sentences by a hand-written rule; the question is read
        vm = VM()
        vm.load('@f1 kin.parent who="Ana" of="Dan"\n@f2 kin.parent who="Dan" of="Mia"\n' + QUESTION)
        made = vm.step(vm.call('tool.deduce', about='w5'))
        self.assertIn('kin.grandparent who="Ana" of="Mia"', [str(vm.wmem[i]).split(' ', 1)[1] for i in made])
        grand = next(i for i in made if vm.wmem[i].type == 'kin.grandparent')
        self.assertEqual(vm.proof[grand]['via'], 'grand')
        vm.step(vm.call('tool.halt', answer=grand))
        self.assertEqual(vm.answer, 'kin.grandparent who="Ana" of="Mia"')

    def test_the_proposed_contracts_load_in_sopworld(self):
        import subprocess
        for name in ('narrative', 'decomposition'):
            out = subprocess.run(['node', os.path.join(ROOT, 'tools', 'check-schemas.mjs'), SOPWORLD,
                                  os.path.join(ROOT, 'schemas', 'wirevm.sop'), os.path.join(ROOT, 'archive', 'schemas', 'proposed', f'{name}.sop'),
                                  '--', os.path.join(ROOT, 'archive', 'schemas', 'proposed', f'{name}-example.sop')],
                                 capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_a_fact_from_an_earlier_turn_is_found_and_used(self):
        session = {}
        VM(ctxt=session, name='t1').remember('@f1 kin.parent who="Ana" of="Dan"')     # turn 1 only states a fact
        vm = VM(ctxt=session, name='t2')
        vm.load(ASK + '\n@f2 kin.parent who="Dan" of="Mia"')         # turn 2 asks; one parent fact is missing here
        alone = vm.fork()
        made = alone.step(alone.call('tool.deduce', about='w10'))
        self.assertNotIn('kin.grandparent', [alone.wmem[i].type for i in made])       # alone it cannot be derived
        calls = search.find_calls(vm, 'kin.grandparent who="Ana" of="Mia"', ['tool.ctx-find', 'tool.deduce'], 2)
        self.assertEqual([c[0] for c in calls], ['tool.ctx-find', 'tool.deduce', 'tool.halt'])
        for name, params in calls:
            vm.step(vm.call(name, **params))
        self.assertEqual(vm.answer, 'kin.grandparent who="Ana" of="Mia"')
        self.assertEqual(vm.proof[vm.answer_wire], {'via': 'grand', 'from': ['t1.f1', 'f2']})       # the proof rests on turn 1


if __name__ == '__main__':
    unittest.main()
