"""Checks of the offline disclosure boundary, separate from the public tool suite."""
from unittest import TestCase, main

from archive import Step
from independence import Act, Kind, block, branches, consume
from simulate import eligible


def ask(*fields,service='s',example=False):
    return Step(Kind.REQUEST,Act.ask(service,fields),example)


def supplied(*fields,service='s'):
    return dict(frames=[dict(service=service,actions=[dict(act='INFORM',slot=k) for k in fields])])


class Independence(TestCase):
    def setUp(self):
        self.turns=[supplied(),{},supplied('a','b'),{},supplied('c')]
        self.steps=[ask('a','b'),ask('c'),Step(Kind.OPERATION,None)]

    def test_exact_sets_only(self):
        self.assertEqual(block(self.turns,self.steps),2)
        for altered in (supplied('a'),supplied('a','b','c'),supplied('a','a','b'),
                        supplied('a','b',service='other')):
            self.assertEqual(block([*self.turns[:2],altered,*self.turns[3:]],self.steps),0)
        self.assertEqual(block([supplied('b'),*self.turns[1:]],self.steps),0)
        self.assertEqual(block(self.turns,[ask('a','b',example=True),*self.steps[1:]]),0)
        self.assertEqual(block(self.turns,[self.steps[0],Step(Kind.CONFIRM,None)]),0)

    def test_no_partial_release_reuse_or_cross_service(self):
        options=[Act(Kind.STOP),self.steps[0].action,self.steps[1].action,
                 ask('c','a','b').action,ask('a','c').action,ask('c',service='other').action]
        left=(0,1,2)
        self.assertEqual(branches(self.steps,2,left,options),{1:(0,),2:(1,),3:(0,1)})
        for j,choice in enumerate(options):
            self.assertEqual(eligible(self.steps,2,left,choice),
                             branches(self.steps,2,left,options).get(j,()))
        after=consume(left,(1,))
        self.assertEqual(branches(self.steps,2,after,options),{1:(0,)})
        with self.assertRaises(ValueError):
            consume(after,(1,))
        with self.assertRaises(ValueError):
            consume(left,(0,0))
        self.assertEqual(consume(after,(0,)),consume(left,(0,1)))

    def test_barrier_only_releases_recorded_step(self):
        left=(0,1,2)
        self.assertEqual(eligible(self.steps,0,left,self.steps[1].action),())
        self.assertEqual(eligible(self.steps,0,left,self.steps[0].action),(0,))
        hinted=[ask('a','b',example=True),*self.steps[1:]]
        self.assertEqual(eligible(hinted,0,left,self.steps[0].action),())


if __name__=='__main__':
    main()
