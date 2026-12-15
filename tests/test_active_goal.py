import unittest
from types import SimpleNamespace
from unittest.mock import Mock
import torch
from wirevm.tools.active_goal import Continuity,consider
from wirevm.tools.destinations import WIDTH


class GoalTests(unittest.TestCase):
    def test_disabling_a_tool_preserves_the_goal(self):
        inspector,model = Mock(),Mock()
        item = SimpleNamespace(service='s',name=('s','a'),required=('x','y'))
        inspector.catalog.methods = [item]
        inspector.inspect.return_value = SimpleNamespace(method=torch.tensor(0),role=torch.tensor(1),
                                                         product=torch.tensor(.8))
        model.membership.return_value = .9
        x = consider(inspector,model,[None])
        y = consider(inspector,model,[None],('s',))
        z = consider(inspector,model,[None],('other',))
        self.assertEqual(x,z)
        self.assertEqual((x.destination,x.field),(y.destination,y.field))
        self.assertTrue(x.proposed)
        self.assertFalse(y.proposed)
        model.membership.return_value = .4
        self.assertFalse(consider(inspector,model,[None]).proposed)

    def test_last_message_alone_cannot_read_the_other_turns(self):
        pts = torch.randn(8,2*WIDTH)
        net = Continuity().eval()
        paths = torch.tensor([[[0,1],[2,3]],[[0,4],[5,3]]])
        a,b = net(paths,pts,context=False)
        torch.testing.assert_close(a,b)

    def test_padding_does_not_provide_history(self):
        pts = torch.randn(8,2*WIDTH)
        net = Continuity().eval()
        paths = torch.tensor([[[0,1],[2,3],[0,0]]])
        torch.testing.assert_close(net(paths,pts),net(paths[:,:2],pts))
        with self.assertRaises(ValueError):
            net.membership([None,None])
