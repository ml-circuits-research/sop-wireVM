from types import SimpleNamespace
from unittest import TestCase
from wirevm.tools.answer_frame import AnswerFrame, requested_scope
from wirevm.tools.intervention import Act,Kind
from wirevm.tools.discourse import Contract


class TestAnswerFrame(TestCase):
    def setUp(self):
        self.x=Act.ask('s',['x'])
        self.y=Act.ask('s',['y'])

    def test_only_simultaneously_compatible_requests(self):
        self.assertEqual(requested_scope([self.y,self.x]),('s',frozenset({'x','y'})))
        for actions in ([],[self.x],[self.x,Act.ask('s',['x','y'])],
                        [self.x,Act.ask('other',['y'])],[self.x,Act(Kind.CONFIRM,'s')],
                        [self.y,self.x,Act(Kind.OPERATION,'s')]):
            self.assertIsNone(requested_scope(actions))

    def test_public_binding_preserves_original_timeline_and_transactions(self):
        def item(s,m,fields,tx=False):
            contract=Contract(s,m,tuple(fields),(),tx,frozenset())
            return SimpleNamespace(projection=SimpleNamespace(contract=contract),values={'x':m})
        pool=[item('s','read','xy'),item('s','write','xy',True),item('s','partial','x'),
              item('other','same','xy')]
        original=SimpleNamespace(decisions=pool+[item('s','missing','xy')])
        joined=SimpleNamespace(decisions=pool+[item('s','unseen','xy')])
        calls=[]
        def project(messages):
            calls.append(messages)
            return original if len(calls)==1 else joined
        view=SimpleNamespace(project=project,menu=lambda messages,actions,opts,revisions:
                             (messages,actions,opts,revisions))
        text=[('start',''),('one',''),('two','')]
        actions=[self.x,self.y]
        self.assertEqual(AnswerFrame(view).observe(text,actions),
                         (text,actions,original,{('s','read'):{'x':'read'}}))
        self.assertEqual(calls,[text,[text[0],('one two','')]])
