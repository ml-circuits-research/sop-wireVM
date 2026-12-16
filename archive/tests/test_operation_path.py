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

    def test_scope_at_last_operation_keeps_destination_and_values_independent(self):
        calls = self.active + [('result',None,(('new','lookup'),{},[])),('request',None,None),
                               ('question',None,None),('answer',None,None)]
        other = SimpleNamespace(service='other')
        self.policy.nominate = Mock(return_value=other)
        for destination in (False,True):
            for arguments in (False,True):
                self.policy.global_projection(calls,recent_destination=destination,recent_binding=arguments)
                self.policy.nominate.assert_called_with(calls[-3:] if destination else calls)
                self.policy.dialogue.interpreter.bind.assert_called_with(calls[-3:] if arguments else calls,other)

    def test_short_history_cannot_bypass_departure_contract(self):
        self.policy.nominate = Mock(return_value=SimpleNamespace(service='service'))
        self.assertIsNone(self.policy.global_projection(self.active,recent_destination=True))
        self.policy.dialogue.interpreter.bind.assert_not_called()
        self.policy.global_projection(self.opening,recent_destination=True,recent_binding=True)
        self.policy.dialogue.interpreter.bind.assert_called_once_with(self.opening,self.policy.nominate.return_value)
