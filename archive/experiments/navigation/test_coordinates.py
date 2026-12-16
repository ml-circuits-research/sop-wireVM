"""Structural tests. The encoder is not given distances or preferred actions."""
from itertools import product
import unittest
from wirevm.tools.navigation import Navigation
from wirevm.tools.predictive_coordinates import Coordinates


def project(nav):
    return Coordinates(nav.positions(),nav.transitions,lambda b: all(mask==0 for _,mask in b))


class Predictive(unittest.TestCase):
    def verify(self,nav):
        m=project(nav)
        policy=m.policy()
        ranks={}
        actions={}
        for x in nav.positions():
            z=m.encode(x)
            self.assertEqual(policy[z],(nav.distance(x),nav.optimal(x)))
            self.assertEqual(m.finished(z),nav.distance(x)==0)
            expected={event:m.encode(y) for event,y in nav.transitions(x)}
            self.assertEqual(dict(m.transitions(z)),expected)
            self.assertEqual(ranks.setdefault(z,nav.distance(x)),nav.distance(x))
            self.assertEqual(actions.setdefault(z,nav.optimal(x)),nav.optimal(x))
            for j,(kind,events) in enumerate(m.tests):
                y=x
                for a,o in events:
                    try:
                        y=nav.advance(y,a,o)
                    except ValueError:
                        yes=False
                        break
                else:
                    yes=kind=='possible' or nav.distance(y)==0
                self.assertEqual(bool(z & (1<<j)),yes)
        return m

    def test_over_all_small_maps(self):
        for destinations in product(range(3),repeat=6):
            moves={x:{a:[destinations[2*x+a]] for a in (0,1)} for x in range(3)}
            for visible in (0,1):
                for bits in range(1,8):
                    region={s for s in range(3) if (1<<s)&bits}
                    self.verify(Navigation(moves,{0:0,1:0,2:visible},[0,1],[region],limit=100))

    def test_known_location_cannot_be_inferred_from_latest_observation(self):
        moves={0:{'left':[4],'right':[5],'probe':[2]},
               1:{'left':[5],'right':[4],'probe':[3]},
               2:{'return':[0]},3:{'return':[1]},4:{},5:{}}
        nav=Navigation(moves,{0:'hall',1:'hall',2:'A',3:'B',4:'out',5:'dead'},
                       [0,1],[[4]],limit=32)
        m=self.verify(nav)
        initial=m.encode(nav.start)
        returns={m.advance(m.advance(initial,'probe',o),'return','hall') for o in 'AB'}
        self.assertEqual(len(returns|{initial}),3)
        with self.assertRaises(ValueError):
            m.advance(initial,'probe','missing')

    def test_merge_equivalent_futures(self):
        moves={0:{'a':[1,2]},1:{'b':[3]},2:{'b':[3]},3:{}}
        nav=Navigation(moves,{0:'start',1:'A',2:'B',3:'end'},[0],[[3]],limit=8)
        m=self.verify(nav)
        self.assertEqual(m.advance(m.encode(nav.start),'a','A'),m.advance(m.encode(nav.start),'a','B'))

    def test_dependent_and_empty_tests(self):
        nav=Navigation({0:{'a':[0]}},{0:'x'},[0],[[0]],limit=8)
        self.assertEqual(len(self.verify(nav).tests),1)
        nav=Navigation({0:{'a':[0]}},{0:'x'},[0],[[]],limit=8)
        self.assertEqual(len(self.verify(nav).tests),1)


if __name__=='__main__':
    unittest.main()
