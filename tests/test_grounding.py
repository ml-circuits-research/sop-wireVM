"""Answer correctness is distinct from the evidence for that answer."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from types import SimpleNamespace
import unittest

from wirevm.sop import parse
from wirevm.tools.conversation import World,Fact

spec=spec_from_file_location('grounding',Path(__file__).resolve().parents[1]/'experiments/editor/grounding.py')
scoring=module_from_spec(spec)
spec.loader.exec_module(scoring)


class Grounding(unittest.TestCase):
    def setUp(self):
        self.state=SimpleNamespace(world=World((
            Fact('user','person','city','Paris',0,'user',True),
            Fact('user','person','city','Rome',2,'user',True),
            Fact('assistant','person','city','Rome',4,'user',True))))
        self.row={'calls':'@t3 tool.dialog-report finding=$d2','trace':self.answer('user','Rome')}

    @staticmethod
    def answer(who,city):
        return (f'@d2 talk.finding subject="{who}" field="city" status="known" content="{city}" '
                '@t3 tool.dialog-report finding=$d2')

    def assess(self,who,city):
        m={'answered':city=='Rome'}
        y=SimpleNamespace(session=self.state,events=parse(self.answer(who,city)))
        scoring.score(self.state,self.state,self.state,y,self.row,m)
        return m

    def test_same_surface_wrong_person(self):
        self.assertTrue(self.assess('user','Rome')['grounded'])
        m=self.assess('assistant','Rome')
        self.assertTrue(m['answered'] and m['wrong_subject'] and m['unsupported_answer'])
        self.assertFalse(m['grounded'])

    def test_same_surface_wrong_evidence_turn(self):
        trace=self.answer('user','Rome')
        self.row['trace']=trace.replace(' @t3',' turn=2 @t3')
        result=SimpleNamespace(session=self.state,events=parse(trace.replace(' @t3',' turn=0 @t3')))
        metrics={'answered':True}
        scoring.score(self.state,self.state,self.state,result,self.row,metrics)
        self.assertTrue(metrics['wrong_source_turn'])
        self.assertFalse(metrics['grounded'])

    def test_refused_turn_does_not_shift_evidence(self):
        trace=self.answer('user','Rome')
        self.row['trace']=trace.replace(' @t3',' turn=4 @t3')
        result=SimpleNamespace(session=self.state,events=parse(trace.replace(' @t3',' turn=2 @t3')))
        metrics={'answered':True}
        scoring.score(self.state,self.state,self.state,result,self.row,metrics,{0:0,2:4})
        self.assertTrue(metrics['grounded'])
        self.assertFalse(metrics['wrong_source_turn'])

    def test_replaced_report(self):
        trace=self.answer('user','Rome')+' @d3 draw.result by=$t3 text="Rome." @d4 draw.result by=$t4 text="Hello."'
        self.assertIsNone(scoring.evidence(parse(trace)))

    def test_old_value(self):
        m=self.assess('user','Paris')
        self.assertTrue(m['stale_answer'])
        self.assertFalse(m['grounded'])
