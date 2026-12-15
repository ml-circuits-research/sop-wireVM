"""Validate the reference frame and the grouped phrase intervention."""
import unittest
from datetime import date,timedelta
from unittest.mock import patch
from wirevm.tools.discourse import surface
from wirevm.tools.entry_evidence import dates,calendar_keys
from wirevm.tools.entry_lexicon import ObservedNames,independent,segments,reliable


class TestCalendar(unittest.TestCase):
    def day(self,text,reference):
        return [value for a,b,value in dates(surface(text),reference)]

    def test_reference_changes(self):
        for year in (2023,2024):
            start = date(year,1,1)
            for n in range((date(year+1,1,1)-start).days):
                ref = start+timedelta(days=n)
                for word,delta in [('today',0),('tomorrow',1),('day after tomorrow',2),('yesterday',-1)]:
                    self.assertEqual(self.day(word,ref),[(ref+timedelta(days=delta)).isoformat()])
        self.assertEqual(self.day('tomorrow',None),[])

    def test_reject_invalid_and_incompatible_year(self):
        ref = date(2024,2,2)
        self.assertEqual(self.day('the 30th of this month',ref),[])
        self.assertEqual(self.day('April 31st',ref),[])
        self.assertEqual(self.day('March 15th 2017',ref),[])
        self.assertEqual(self.day('the 10th of June',ref),['2024-06-10'])
        self.assertEqual(self.day('on the 29th of this month',ref),['2024-02-29'])

    def test_prior_order_and_weekdays(self):
        self.assertEqual(calendar_keys({'end_date','start_date'}),('start_date','end_date'))
        self.assertEqual(calendar_keys({'date_a','date_b'}),())
        self.assertEqual(self.day('next Friday',date(2026,1,2)),['2026-01-09'])
        self.assertEqual(self.day('Monday next week',date(2026,1,2)),['2026-01-05'])

class TestNames(unittest.TestCase):
    def test_support_and_context(self):
        self.assertFalse(reliable(3,3,0))
        self.assertFalse(reliable(45,50,.85))
        counts = ObservedNames()
        counts.seen['target'] = 48
        counts.count['target','A'] = 12
        link = ['target','alpha','A',6,6,6,6]
        def control(shift):
            background = [({('alpha',)},('target','context'),dict(target='A',context=i if shift else 1))
                          for i in range(12)]
            return list(independent([link],background,counts))
        self.assertEqual(control(False),[0])
        self.assertEqual(control(True),[1])

    def test_reject_unsupported_spans(self):
        with patch('wirevm.tools.entry_lexicon.read_words',return_value={'city'}):
            self.assertEqual(list(segments('City name','sample')),[(0,1,('city',))])
            self.assertFalse(list(segments('Not this city','sample')))
            self.assertFalse(list(segments('Maybe this city','sample')))


class TestEntryPolicy(unittest.TestCase):
    def test_proposal_requires_valid_speaker_sequence(self):
        from wirevm.tools.entry_evidence import GroundedPolicy
        engine = GroundedPolicy(None,None,filtered=True)
        with self.assertRaises(ValueError):
            engine.propose([])
        with self.assertRaises(ValueError):
            engine.propose([('opening',None,('unsupported',))])

    def test_incomplete_and_conflicting_readings(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        from wirevm.tools.entry_evidence import GroundedPolicy,Anchor
        policy = Mock()
        evidence = Mock()
        controller = GroundedPolicy(policy,evidence,filtered=True)
        role = SimpleNamespace(required=('when','place'))
        policy.global_projection.return_value = SimpleNamespace(values={'when':'D'},contract=role)
        trace = [('request',None,None)]
        link = Anchor('B','phrase',0,0,1)
        evidence.read.return_value = ({},{'place':link},{})
        self.assertFalse(controller.propose(trace).complete)
        evidence.read.return_value = ({},{'place':link},{'place':link})
        proposal = controller.propose(trace)
        self.assertTrue(proposal.complete)
        self.assertEqual(proposal.values,{'when':'D','place':'B'})
        evidence.read.return_value = ({'when':link},{},{})
        with self.assertRaises(ValueError):
            controller.propose(trace)
