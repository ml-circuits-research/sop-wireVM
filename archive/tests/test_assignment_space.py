import itertools
import unittest
from types import SimpleNamespace as Struct

import numpy as np
import torch

from wirevm.tools.argument_sources import Decision
from wirevm.tools.assignment_model import Assignments
from wirevm.tools.assignment_space import best_assignment,compare,marginal_choice,project
from wirevm.tools.discourse import Contract,Link
from wirevm.tools.projected_turn import Projection
from wirevm.tools.revisable_state import Alternative


class SourceMixture(unittest.TestCase):
    def test_exact_against_enumeration(self):
        rng = np.random.default_rng(239)
        for j in range(120):
            w = rng.dirichlet(np.ones(1+j%5))
            axes = [rng.dirichlet(np.ones(n),len(w)).T for n in rng.integers(1,5,size=1+j%5)]
            def score(a):
                return np.sum(w*np.prod([p[k] for p,k in zip(axes,a)],axis=0))
            optimum = max(itertools.product(*(range(len(a)) for a in axes)),key=score)
            chosen,_ = best_assignment(w,axes,())
            self.assertEqual(optimum,chosen)
            reverse,_ = best_assignment(w,axes[::-1],())
            self.assertEqual(optimum,reverse[::-1])

    def test_marginals_can_mix_incompatible_sources(self):
        w = np.array([.36,.34,.30])
        a = np.array([[1,0,1],[0,1,0]])
        b = np.array([[1,0,0],[0,1,1]])
        self.assertEqual(marginal_choice(w,[a,b],()),(0,1))
        self.assertEqual(best_assignment(w,[a,b],())[0],(0,0))

    def test_ties_retain_original(self):
        for size in (2,4):
            p = np.full((size,3),1./size)
            w = np.array([.2,.3,.5])
            prior = (1,0)
            self.assertEqual(best_assignment(w,[p,p],prior)[0],prior)
            self.assertEqual(marginal_choice(w,[p,p],prior),prior)

    def test_missing_role_is_integrated_out(self):
        prior = torch.tensor([[.4,.6]]).log()
        probs = torch.tensor([[[[.2,.9],[.8,.1]],[[.4,.5],[.6,.5]]]]).log()
        value = Assignments.likelihood(prior,probs,torch.tensor([[0,-1]])).exp()
        torch.testing.assert_close(value,torch.tensor([.4*.2+.6*.9]))

    def test_support_and_missing_values(self):
        c = Contract('s','m',('x',),('y',),False,frozenset())
        field = dict(description='',is_categorical=False)
        sources = Struct(fields={'s':dict(x=field,y=field)},defaults={c.name:{}})
        policy = Struct(base=Struct(policy=Struct(dialogue=Struct(sources=sources))))
        null = Alternative(None,(),(),(0.,))
        value = Alternative('old',(Link(1,'s','@call','x','old'),),(),(1.,))
        def make(cell):
            p = Projection(2,c,dict(x=(null,cell),y=(null,)),dict(x=cell),True)
            prefix = [('',None,None),('',None,(c.name,{'x':'old'},[])),('',None,None)]
            return project(policy,prefix,Decision(p,{}))
        space = make(value)
        self.assertEqual(space.targets({'x':'unseen'}),(-1,0))
        self.assertEqual(space.targets({'x':'old','y':'unseen'}),(0,-1))
        self.assertEqual(space.links.tolist(),[[False,True],[False,False]])
        with self.assertRaises(ValueError):
            make(Alternative('bad',(Link(3,'s','@result','x','bad'),),(),(1.,)))
        with torch.random.fork_rng(devices=[]):
            model = Assignments(space.x.shape[1])
            for d in compare(space,model)[:2]:
                self.assertEqual(d.values,{'x':'old'})
                self.assertEqual(d.projection.selected['x'].typed[0].step,1)
