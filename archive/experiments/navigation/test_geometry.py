"""Logical checks on the planner, independent of language and of training."""
from itertools import product
import math
import unittest

from necessity import Node, witness
from wirevm.tools.navigation import Navigation, MapLimit


class Geometry(unittest.TestCase):
    def test_exhaustive_small_maps(self):
        # Compare the computed distance with the independent policy consistency
        # checker over all labelled three-point deterministic binary maps,
        # all nonempty goal regions and both possible observation partitions
        # consistent with the two initial positions. Check horizons 0,1,2.
        states = range(3)
        for destinations in product(states,repeat=6):
            moves = {x:{a:[destinations[2*x+a]] for a in (0,1)} for x in states}
            for visible in (0,1):
                obs = {0:0,1:0,2:visible}
                for bits in range(1,8):
                    region = {s for s in states if (1<<s)&bits}
                    nav = Navigation(moves, obs, (0,1), [region], limit=100)
                    def tree(s, k, reached=False):
                        hit = reached or s in region
                        if not k:
                            return Node(obs[s], accepted=hit)
                        edges = [('stop',Node('end',accepted=hit))]
                        for a in (0,1):
                            edges.append((str(a),tree(moves[s][a][0], k-1, hit)))
                        return Node(obs[s],tuple(edges))
                    for k in range(3):
                        expected = witness([tree(x,k) for x in (0,1)], None) is not None
                        self.assertEqual(nav.distance(nav.start)<=k,expected,(moves,obs,bits,k))

    def test_detour_can_reveal_position(self):
        # Both possible starts have a one-step exit. Guessing the direction
        # can strand one of them. The detour first takes us farther from it.
        moves = {0:{'left':[4],'right':[5],'probe':[2]},
                 1:{'left':[5],'right':[4],'probe':[3]},
                 2:{'return':[0]},3:{'return':[1]},4:{},5:{}}
        obs = {0:'hall',1:'hall',2:'A',3:'B',4:'out',5:'dead'}
        nav = Navigation(moves,obs,[0,1],[[4]],limit=32)
        self.assertEqual(nav.distance(nav.start),3)
        self.assertEqual(nav.optimal(nav.start),{'probe'})
        for clue, direction in [('A','left'),('B','right')]:
            p = nav.advance(nav.start,'probe',clue)
            self.assertEqual(nav.distance(p),2)
            p = nav.advance(p,'return','hall')
            self.assertEqual(nav.optimal(p),{direction})
            self.assertEqual(nav.distance(nav.advance(p,direction,'out')),0)
        obs[3]='A'
        blind = Navigation(moves,obs,[0,1],[[4]],limit=32)
        self.assertTrue(math.isinf(blind.distance(blind.start)))

    def test_all_goals_per_trajectory(self):
        # Different branches meet at the same observable point. Neither path
        # has covered both obligations. Pooling visited regions would lie.
        moves = {0:{'go':[1,2]},1:{'back':[3]},2:{'back':[3]},3:{'one':[1],'two':[2]}}
        obs = dict.fromkeys(moves,'x')
        nav = Navigation(moves,obs,[0],[[1],[2]],limit=32)
        mid = nav.advance(nav.advance(nav.start,'go','x'),'back','x')
        self.assertEqual(nav.distance(mid),3)
        self.assertEqual(nav.optimal(mid),{'one','two'})
        either = Navigation(moves,obs,[0],[[1,2]],limit=32)
        self.assertEqual(either.distance(either.start),1)

    def test_no_false_unreachable_when_cut_off(self):
        with self.assertRaises(MapLimit):
            Navigation({0:{'a':[1]},1:{}},{0:'x',1:'y'},[0],[[1]],limit=1)
        nav = Navigation({0:{'a':[1]},1:{}},{0:'x',1:'y'},[0],[[1]],limit=2)
        with self.assertRaises(ValueError):
            nav.advance(nav.start,'a','z')


if __name__=='__main__':
    unittest.main()
