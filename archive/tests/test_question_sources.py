import unittest
from types import SimpleNamespace as Object

import numpy as np
import torch

from wirevm.tools.intervention import Act,Kind
from wirevm.tools.operation_changes import Axis,ChangeSpace
from wirevm.tools.question_sources import addresses,assigned
from wirevm.tools.argument_sources import Decision
from wirevm.tools.projected_turn import Projection
from wirevm.tools.revisable_state import Alternative
from wirevm.tools.revision_model import RevisionModel


def example(at=2):
    cells=(Alternative(None,(),(),()),Alternative('value',(),((-.5,at,0,1),),()))
    c=Object(service='s',required=('x',),optional=())
    d=Decision(Projection(None,c,{'x':cells},{},False),{})
    return ChangeSpace(d,(Axis('x',(None,'value'),((),())),),np.ones((2,3),np.float32),1)


class QuestionSources(unittest.TestCase):
    def setUp(self):
        self.a=Act.ask('s',('x',))
        self.b=Act.ask('s',('y',))

    def test_address_only_changes_support(self):
        space=example()
        aligned=addresses(space,[self.a,self.b])
        shifted=addresses(space,[self.b,self.a])
        self.assertIs(aligned.original,space.original)
        self.assertIs(aligned.axes,space.axes)
        self.assertEqual(aligned.sizes,shifted.sizes)
        np.testing.assert_array_equal(aligned.features[:,:3],space.features)
        self.assertEqual(aligned.features[1,3+6],1)
        self.assertEqual(shifted.features[1,3+6],0)
        other=addresses(space,[Act.ask('t',('x',)),self.b])
        self.assertEqual(other.features[1,3+6],0)

    def test_future_and_system_sources_cannot_participate(self):
        for index in (1,4,-1):
            with self.assertRaises(ValueError):
                addresses(example(index),[self.a])
        with self.assertRaises(ValueError):
            addresses(example(),[Act(Kind.STOP)])

    def test_hiding_addresses_is_independent_of_their_order(self):
        space=example()
        normal=addresses(space,[self.a,self.b])
        shifted=addresses(space,[self.b,self.a])
        model=RevisionModel(normal.features.shape[1]).eval()
        with torch.inference_mode():
            a=assigned([normal],[model],1,3)
            b=assigned([shifted],[model],1,3)
        self.assertEqual(a[0][0].revised.values,b[0][0].revised.values)
        np.testing.assert_array_equal(a[1],b[1])
