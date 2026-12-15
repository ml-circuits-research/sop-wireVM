"""Exercise service transitions without loading any archived conversations."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock
from wirevm.tools.operation_path import PathPolicy


class TestOperationPath(TestCase):
    def setUp(self):
        self.policy = PathPolicy.__new__(PathPolicy)
        self.policy.global_choice = Mock(return_value=(('service','lookup'),{'a':'b'}))
        self.policy.dialogue = Mock()
        self.opening = [('opening',None,None)]
        self.active = self.opening+[('result',None,(('service','lookup'),{'a':'b'},[])),('next',None,None)]

    def local(self,move,complete=False):
        p = SimpleNamespace(movement=move,contract=SimpleNamespace(name=('service','book')),complete=False)
        self.policy.dialogue.propose.return_value = SimpleNamespace(projection=p,complete=complete,values={'n':'3'})

    def test_only_global_at_entry_and_departure(self):
        for prefix in (self.opening,self.active):
            self.local(1)
            a,b = self.policy.choose(prefix)
            self.assertEqual(a,b)
            self.assertIsNotNone(a)
        self.assertEqual(self.policy.global_choice.call_count,2)
        self.policy.dialogue.propose.assert_called_once_with(self.active)

    def test_no_fallback_on_stay_or_missing_argument(self):
        for move in (0,2):
            self.local(move)
            self.assertEqual(self.policy.choose(self.active),(None,None))
        self.policy.global_choice.assert_not_called()

    def test_earlier_proposal_can_remain_incomplete(self):
        self.local(2,True)
        self.assertEqual(self.policy.choose(self.active),(None,(('service','book'),{'n':'3'})))
        self.policy.global_choice.assert_not_called()
