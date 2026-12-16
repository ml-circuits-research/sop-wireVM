from collections import Counter
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

from wirevm.tools.argument_sources import Decision
from wirevm.tools.answer_interpretation import Associations, Channel, Match
from wirevm.tools.discourse import Contract, surface
from wirevm.tools.operation_changes import ObservationFrame, assignments, unique_choices
from wirevm.tools.projected_turn import Projection
from wirevm.tools.revisable_state import Alternative


class OperationChanges(unittest.TestCase):
    def setUp(self):
        self.method = Contract('s','m',('a',),(),False,frozenset())
        field = dict(description='a',is_categorical=False,possible_values=[])
        sources = SimpleNamespace(fields={'s':{'a':field}},defaults={self.method.name:{}})
        base = SimpleNamespace(policy=SimpleNamespace(dialogue=SimpleNamespace(sources=sources)),
                               evidence=SimpleNamespace(origin=None))
        self.policy = SimpleNamespace(base=base)
        null = Alternative(None,(),(),(.0,))
        self.original = Decision(Projection(None,self.method,{'a':(null,)},{},False),{})
        self.table = Associations({},Counter())
        self.mention = {}
        for name,fn in [('speech',lambda text,_:surface(text)),('mentions',lambda *args:self.mention)]:
            mock = patch('wirevm.tools.operation_changes.'+name,side_effect=fn)
            mock.start()
            self.addCleanup(mock.stop)

    def space(self,rows,latest='',service='s',first=''):
        call = ((service,'read'),{'a':'old'},rows)
        prefix = [(first,None,None),('',None,call),(latest,None,None)]
        return ObservationFrame(self.policy,prefix,self.table).project(self.original)

    def test_no_result_by_position_or_from_another_service(self):
        rows = [{'a':'north'},{'a':'south'}]
        self.assertEqual(self.space(rows,first='north').axes[0].values,(None,'old'))
        self.assertEqual(self.space([{},rows[0]]).axes[0].values,(None,'old'))
        self.assertEqual(self.space(rows,'north','other').axes[0].values,(None,))
        a,b = self.space(rows,'north'),self.space(rows[::-1],'north')
        self.assertEqual(a.axes,b.axes)
        np.testing.assert_array_equal(a.features,b.features)
        self.assertEqual(a.axes[0].values,(None,'north','old'))
        self.assertEqual([s.channel for s in a.axes[0].sources[1]],['@result','@user'])
        self.assertEqual(a.select([1]).extra['a'].step,2)
        self.assertEqual(a.select([1]).values,{'a':'north'})
        self.assertTrue(a.select([1]).complete)
        self.assertFalse(a.select([0]).complete)
        self.assertFalse(self.original.complete)

    def test_unanimous_result_and_argument_are_distinct(self):
        space = self.space([{'a':'south'}]*2)
        self.assertEqual(space.select(space.targets({'a':'old'})).extra['a'].channel,'@call')
        result = space.select(space.targets({'a':'south'})).extra['a']
        self.assertEqual((result.channel,result.step,result.support,result.total),('@result',1,2,2))
        self.assertEqual(space.targets({'a':'absent'}),[0])
        with self.assertRaises(ValueError):
            space.select([-1])

    def test_stance_does_not_fill_an_arbitrary_role(self):
        self.mention = {'True':[Match('True',Channel.STANCE.value,0,1)]}
        self.assertEqual(self.space([],'yes').axes[0].values,(None,'old'))
        with self.assertRaises(ValueError):
            ObservationFrame(self.policy,[],self.table)

    def test_shared_control_and_ties(self):
        space = self.space([{'a':'south'}])
        def score(x,mask):
            return x[...,space.boundary+8].masked_fill(~mask,-1e8)
        pooled,relative = assignments([space],[(score,False),(score,True)],space.boundary)
        self.assertFalse(pooled[0].complete)
        self.assertEqual(relative[0].values,{'a':'south'})
        self.assertEqual(unique_choices(torch.tensor([[0.,2.,2.],[0.,1.,2.]])).tolist(),[0,2])
        with self.assertRaises(ValueError):
            assignments([space],[(score,True)],space.boundary+1)
