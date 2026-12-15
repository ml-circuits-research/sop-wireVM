"""The interpreter can propose values from earlier calls and must forget discarded histories."""
from pathlib import Path
import unittest
from unittest.mock import Mock

import numpy as np
import torch

from wirevm.tools.projected_turn import Interpreter


class PreferObserved(torch.nn.Module):
    def forward(self,x,mask):
        y = mask.float()
        y[:,:,0] = 0.
        return y


class TurnTest(unittest.TestCase):
    def setUp(self):
        schema = [dict(service_name='s',intents=[dict(name='m',description='',is_transactional=False,
                       required_slots=['x'],optional_slots=[])],
                       slots=[dict(name='x',description='',is_categorical=True,possible_values=[])])]
        base = Path(__file__).resolve().parents[1]/'models/toolVSS/trajectory-transfer.zip'
        self.model = Interpreter(schema,base,PreferObserved(),Mock(),year=None)
        self.model.selector.advance = lambda before,user,opts,old:np.array([0.,0.,1.]) if old else None
        self.old = ('s','m')
        self.msg = ('',None,None)

    def test_history_must_be_available(self):
        seen = ('',None,(self.old,{'x':'observed'},[]))
        result = self.model.propose([self.msg,seen,self.msg])
        self.assertTrue(result.complete)
        self.assertEqual(result.values,{'x':'observed'})
        self.assertEqual(result.selected['x'].typed[0].step,1)
        self.assertFalse(self.model.propose([self.msg,self.msg],anchor=self.old).complete)
        self.assertIsNone(self.model.propose([self.msg]).movement)

    def test_no_current_or_future_operation(self):
        invalid = ('',None,(self.old,{'x':'future'},[]))
        with self.assertRaises(ValueError):
            self.model.propose([self.msg,self.msg,invalid])
        with self.assertRaises(ValueError):
            self.model.propose([])


if __name__=='__main__':
    unittest.main()
