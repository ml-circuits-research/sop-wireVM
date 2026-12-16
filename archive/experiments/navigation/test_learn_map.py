"""Check reconstruction against independent finite models and withheld objectives."""
from itertools import product
from unittest import TestCase,main

from wirevm.tools.learn_map import Chart,Explorer,Unobserved,distinguish,plan
from wirevm.tools.navigation import MapLimit
from wirevm.tools.predictive_coordinates import Coordinates


class Maps(TestCase):
    def test_all_small_maps(self):
        # Observations can alias positions. The teacher discloses only
        # a sequence of moves on which the conjecture is refuted.
        for code in product(range(3),repeat=6):
            edges = tuple({0:code[2*i],1:code[2*i+1]} for i in range(3))
            for marks in [(0,0,0),(0,0,1),(0,1,0),(0,1,1),(0,1,2)]:
                truth = Chart(marks,edges)
                learner = Explorer((0,1), truth.observe,limit=64)
                recovered = learner.learn(lambda h:distinguish(truth,h))
                self.assertIsNone(distinguish(truth,recovered))
                self.assertLessEqual(len(recovered.edges),3)
                for word in product((0,1),repeat=5):
                    self.assertEqual(truth.observe(word),recovered.observe(word))

    def test_unknown_is_not_impossible(self):
        observations = {():'same', ('a',):None}
        def probe(word):
            if word not in observations:
                raise Unobserved(word)
            return observations[word]
        learner = Explorer(('a','b'),probe,limit=12)
        with self.assertRaises(Unobserved):
            learner.conjecture()
        self.assertNotIn(('b',),learner.samples)
        observations['b',] = 'new'
        observations['b','a'] = None
        observations['b','b'] = None
        self.assertEqual(learner.conjecture().marks,('same','new'))
        with self.assertRaises(MapLimit):
            Explorer(('a','b'),probe,limit=1).conjecture()

    def test_one_trajectory_can_force_several_new_positions(self):
        n=12
        m=Chart(tuple([0]*(n-1)+[1]),tuple({'a':(i+1)%n} for i in range(n)))
        l=Explorer(('a',),m.observe,limit=500)
        held=('a',)*(n-1)
        guess=l.learn(lambda h: held if h.observe(held)!=m.observe(held) else None)
        self.assertEqual(guess.observe(held),1)
        self.assertGreater(len(l.tests),1)
        self.assertNotIn(('a',)*(2*n-1),l.samples)
        self.assertEqual(guess.observe(('a',)*(2*n-1)),1)

    def test_learning_blocked_edges_and_delayed_information(self):
        charts=[]
        for signal,good in [('A','left'),('B','right')]:
            bad = 'left' if good=='right' else 'right'
            real=Chart(('hall',signal,'hall','exit','trap'),(
                {'probe':1,good:3,bad:4},{'return':2},{good:3,bad:4},{},{}))
            learner=Explorer(('probe','left','right','return'),real.observe,limit=128)
            charts.append(learner.learn(lambda h:distinguish(real,h)))
            self.assertTrue(learner.counterexamples)
        for target in ('exit','trap'):
            nav=plan(charts,[{target}],limit=32)
            m=Coordinates(nav.positions(),nav.transitions,lambda b:all(mask==0 for _,mask in b))
            v=m.encode(nav.start)
            policy=m.policy()
            self.assertEqual(policy[v],(3,{'probe'}))
            for i,signal in enumerate(('A','B')):
                at=m.advance(m.advance(v,'probe',signal),'return','hall')
                self.assertEqual(policy[at][0],1)
                direction,=policy[at][1]
                self.assertEqual(charts[i].observe(('probe','return',direction)),target)

    def test_ambiguity_under_partial_coverage(self):
        a=Chart(('x','x'),({'a':1},{'a':1}))
        b=Chart(('x','x','y'),({'a':1},{'a':2},{}))
        self.assertEqual(a.observe(('a',)),b.observe(('a',)))
        self.assertEqual(distinguish(a,b),('a','a'))
        learner=Explorer(('a',),b.observe,limit=30)
        self.assertIsNotNone(distinguish(learner.learn(lambda _:None),b))
        self.assertIsNone(distinguish(learner.learn(lambda h:distinguish(h,b)),b))


if __name__=='__main__':
    main()
