import unittest
from types import SimpleNamespace

import numpy as np
import torch

from wirevm.tools.argument_sources import Decision
from wirevm.tools.discourse import Contract
from wirevm.tools.intervention import Act, Kind, Interventions
from wirevm.tools.joint_transition import Options
from wirevm.tools.projected_turn import Projection
from wirevm.tools.reply_binding import candidate_rows, field_observations, Field, ReplyBinder
from wirevm.tools.revisable_state import Alternative


class ReplyBindingTests(unittest.TestCase):
    def setUp(self):
        self.method = Contract('s','m',('a',),('b',),True,frozenset())
        fields = {k:{'name':k,'description':k,'is_categorical':False,'possible_values':[]}
                  for k in ('a','b')}
        schema = [dict(service_name='s', slots=list(fields.values()), intents=[
            dict(name='m',required_slots=['a'],optional_slots={'b':'dontcare'},
                 description='',is_transactional=True)])]
        sources = SimpleNamespace(fields={'s':fields})
        base = SimpleNamespace(policy=SimpleNamespace(dialogue=SimpleNamespace(sources=sources)),
                               evidence=SimpleNamespace(origin=None))
        self.view = Interventions(schema,SimpleNamespace(base=base),3)
        null = Alternative(None,(),(),(0.,))
        found = Alternative('x',(),((.4,2,0,1),),(.1,))
        grid = {'a':(null,found),'b':(null,found)}
        self.original = Decision(Projection(None,self.method,grid,{'a':found},True),{})
        self.messages = [('start',None),('x',None)]

    def test_question_locations(self):
        actions = [Act.ask('other',['a']),Act.ask('s',['a','b']),Act.ask('s',['a']),
                   Act.propose(self.method,{'a':'x'},True)]
        self.assertEqual(field_observations([None]*5,actions,'s','a'),{2:2,3:1})
        with self.assertRaises(ValueError):
            field_observations([None]*4,actions,'s','a')

    def test_change_request_keeps_all_blind_inputs_and_sources(self):
        def field(k):
            return next(candidate_rows(self.view.policy,self.messages,[Act.ask('s',[k])],self.original))
        a,b = field('a'),field('b')
        self.assertEqual(a.values,b.values)
        self.assertEqual(a.sources,b.sources)
        self.assertFalse(np.array_equal(a.features,b.features))
        np.testing.assert_array_equal(a.features[:,:a.boundary],b.features[:,:a.boundary])
        with torch.random.fork_rng(devices=[]):
            rank = ReplyBinder(a.features.shape[1],a.boundary)
            batch = torch.from_numpy(np.stack((a.features,b.features)))
            out = rank(batch,blind=True)
            self.assertTrue(torch.equal(out[0],out[1]))

    def test_ties_omit_and_unwitnessed_selection_fails(self):
        a = Field('a',(None,'x'),((),()),np.zeros((2,2)),1)
        self.assertIsNone(a.choose([1,1]))
        with self.assertRaises(ValueError):
            a.choose([0,2])
        with self.assertRaises(ValueError):
            a.choose([np.nan,2])

    def test_new_argument_requires_a_new_confirmation(self):
        observed = [Act.propose(self.method,{'a':'x'},True)]
        opts = Options((self.original,),np.zeros((1,1)),1,0,0)
        def menu(values):
            return self.view.menu(self.messages,observed,opts,{self.method.name:values}).choices
        self.assertTrue(any(a.kind==Kind.OPERATION for a in menu({'a':'x'})))
        self.assertFalse(any(a.kind==Kind.OPERATION for a in menu({'a':'y'})))
        self.assertFalse(any(a.kind in (Kind.OPERATION,Kind.CONFIRM) for a in menu({})))
        with self.assertRaises(ValueError):
            menu({'other':'z'})
        self.assertEqual(self.original.values,{'a':'x'})
