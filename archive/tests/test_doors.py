"""The door tool on stored readings: what a run may tie, and the two ways it may end."""
import unittest

from wirevm import reading
from wirevm.tools import doors


class Doors(unittest.TestCase):
    def setUp(self):
        read = reading.Readings('rvss').read
        self.said = read(['My doctor is Clara.', 'Your doctor is David.'])
        self.ask, = read(['Do you recall my doctor?'])

    def test_a_tie_goes_from_the_request_to_an_earlier_turn(self):
        vm, ids = doors.machine(self.said, self.ask)
        menu = vm.candidates(doors.NAMES)
        ties = [args for name, args in menu if name == 'tool.refer']
        self.assertTrue(ties)
        self.assertTrue(all(a['mention'] in ids[-1] and a['to'] not in ids[-1] for a in ties))
        stops = [args['answer'] for name, args in menu if name == 'tool.halt']
        self.assertTrue(stops and all(vm.wmem[i].get('form') == 'interrogative' and i in ids[-1] for i in stops))

    def test_a_run_ends_on_the_reached_statement_or_on_the_question(self):
        vm, ids = doors.machine(self.said, self.ask)
        mine = next(i for i in ids[0] if vm.wmem[i].get('head') == 'doctor')
        asked = next(i for i in ids[-1] if vm.wmem[i].get('head') == 'doctor')
        vm.step(vm.call('tool.refer', mention=asked, to=mine))
        self.assertEqual(vm.candidates(['tool.refer']), [])
        ends = {args['answer'] for name, args in vm.candidates(['tool.halt'])}
        reached, = vm.reached()
        self.assertIn(reached, ids[0])
        self.assertEqual(ends, {reached} | {i for i in ids[-1] if vm.wmem[i].get('form') == 'interrogative'})
        self.assertEqual([vm.wmem[i].get('head') for i in vm.said(reached)], ['Clara'])
        other = vm.fork()
        vm.step(vm.call('tool.halt', answer=reached))
        self.assertEqual(vm.outcome(), ('source', reached))
        self.assertIn(reached, [w.id for w in vm.support(vm.answer_wire)])
        other.step(other.call('tool.halt', answer=next(i for i in ids[-1] if other.wmem[i].type == 'syntax.clause')))
        self.assertEqual(other.outcome()[0], 'open')

    def test_a_statement_no_tie_reaches_is_refused(self):
        vm, ids = doors.machine(self.said, self.ask)
        clause = next(i for i in ids[1] if vm.wmem[i].type == 'syntax.clause')
        self.assertEqual(vm.check(vm.call('tool.halt', answer=clause)), 'no tie reaches this statement')


if __name__ == '__main__':
    unittest.main()
