import unittest
import numpy as np

from wirevm.tools.pair_choice import coordinates, select
from wirevm.tools.clarification import path
from wirevm.tools.pair_choice import outcomes


class LocalChoice(unittest.TestCase):
    def test_partial_observations_and_symmetry(self):
        axes = ('a','b','c','d')
        pair = [dict(a='x',b='0',c='v'), dict(a='y',b='0')]
        x = coordinates(axes,pair,('b',))
        np.testing.assert_array_equal(x, [[0,2,0],[1,2,1],[0,1,0],[0,0,0]])
        np.testing.assert_array_equal(x,coordinates(axes,pair[::-1],('b',)))
        np.testing.assert_array_equal(x,coordinates(tuple('wxyz'),[
            dict(w='s',x='1',y='z'),dict(w='r',x='1')],('x',)))

    def test_learning_targets_match_the_tool(self):
        from itertools import product
        axes = tuple('abc')
        for pattern in product(range(3), repeat=3):
            rows = [dict.fromkeys(axes,'0'), {k:str(v) for k,v in zip(axes,pattern) if v!=2}]
            for goals in [('a',),('a','b')]:
                actions = outcomes(axes,rows,goals)
                tree = path(axes, rows, goals, axes, budget=1)
                self.assertEqual(bool(actions), tree is not None)
                if tree:
                    self.assertIn(tree.field,actions)
                self.assertFalse(set(goals).intersection(actions))

    def test_empty_goal_and_action_selection(self):
        weights = dict(input=np.eye(3),bias=np.zeros(3),
                       ask=np.array([0.,1.,-1.]),answer=np.zeros(3),offset=0.)
        pair = [dict(a='0',b='x'),dict(a='0',b='y')]
        self.assertIsNone(select(weights,('a','b'),pair,()))
        self.assertEqual('b',select(weights,('a','b'),pair,('a',)))
        weights['offset'] = 10.
        self.assertEqual('',select(weights,('a','b'),pair,('a',)))
