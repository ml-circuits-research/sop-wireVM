"""Tests of the finite decision procedure only. No model is trained or scored."""
import unittest
from necessity import Node, requirement, witness


def choose(signal, right):
    return Node(signal, tuple((a, Node('',accepted=a==right)) for a in ('left','right')))


def ask(child, name='inspect'):
    return Node('start', ((name,child),))


class Necessity(unittest.TestCase):
    def test_blind_route(self):
        self.assertEqual(requirement([ask(choose('A','left')),ask(choose('B','left'))]),
                         'outcomes_unnecessary')

    def test_fresh_result(self):
        self.assertEqual(requirement([ask(choose('A','left')),ask(choose('B','right'))]),
                         'latest_suffices')

    def test_delayed_observation(self):
        def world(signal,answer):
            return ask(Node(signal,(('advance',choose('same',answer)),)))
        group=[world('A','left'),world('B','right')]
        self.assertEqual(requirement(group),'earlier_outcome_required')
        self.assertIsNotNone(witness(group,4))

    def test_visibility_of_action_menu(self):
        self.assertEqual(requirement([ask(choose('A','left'),'x'),ask(choose('B','right'),'y')]),
                         'outcomes_unnecessary')

    def test_no_hidden_state_cheat(self):
        self.assertEqual(requirement([ask(choose('same','left')),ask(choose('same','right'))]),
                         'observations_insufficient')
        self.assertEqual(requirement([ask(choose('same','neither'))]),'unreachable')

    def test_backtrack_over_equal_options(self):
        any_action = Node('same',tuple((a,Node('',accepted=True)) for a in ('left','right')))
        self.assertEqual(requirement([ask(any_action),ask(choose('same','right'))]),
                         'outcomes_unnecessary')

    def test_reject_incomplete_or_different_input(self):
        with self.assertRaises(ValueError):
            requirement([ask(Node('',complete=False))])
        with self.assertRaises(ValueError):
            requirement([ask(choose('a','left')),choose('b','left')])


if __name__=='__main__':
    unittest.main()
