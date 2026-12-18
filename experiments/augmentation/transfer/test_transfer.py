"""Admission, original clock, eligibility and paired session bootstrap controls."""
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest

from admission import Cohort, HERE, bind_goals, disjoint, goal_digest, join, objectives, select, tags
from intervals import compare, summarize


def fixture():
    statuses = [dict(source='mod',session='abc',turn=i,committed_turn=i-1,example=kind,
                     judges={'review':dict(verdict='accept')})
                for i,kind in enumerate(('skip','context','target'))]
    report = dict(format='simulated-evaluation-v1',turns=statuses,judges=['review'])
    group = [dict(source='mod',session='abc',turn=i,example=kind,module='simulated',split='transfer')
             for i,kind in enumerate(('context','target'))]
    return report,[group]


class Admission(unittest.TestCase):
    def test_executor_only_sources_do_not_replace_transfer_reviews(self):
        report,groups = fixture()
        source = dict(seed='s',purpose='training',design='open',criterion='any-commit')
        report.update(format='simulated-executor-training-v1',judges=[],reviews=[],modules=[dict(source='mod')],
                      training_sources={'mod':source})
        for r in report['turns']:
            r.update(judges={},attempted=3,decisions=2,rejected_steps=[0],rolled_back_steps=[],reason='accepted')
        for row in groups[0]:
            row['split']='train'
        self.assertEqual(join(report,groups)[('abc',1)],('abc',2))
        with self.assertRaises(ValueError):
            join(report,groups,True)
        for extra in (dict(judges=['x']),dict(reviews=['x']),dict(training_sources={})):
            with self.assertRaises(ValueError):
                join({**report,**extra},groups)
        for change in (dict(rolled_back_steps=[0]),dict(decisions=3),dict(reason='positions-overflow'),
                       dict(step_review={}),dict(judges={'x':{'verdict':'accept'}})):
            bad = report['turns'][:-1]+[{**report['turns'][-1],**change}]
            with self.assertRaises(ValueError):
                join({**report,'turns':bad},groups)
        brief = dict(session='a',kind='brief',item='human',field='style',value='topic')
        obj = objectives([brief])['a']
        other = objectives([dict(brief,value='new topic')])['a']
        self.assertNotEqual(goal_digest(obj,'open'),goal_digest(other,'open'))
        with self.assertRaises(ValueError):
            goal_digest(obj)
        with self.assertRaises(ValueError):
            goal_digest(obj+other,'open')

    def test_clock_votes_and_split(self):
        report,groups = fixture()
        self.assertEqual(join(report,groups,True)[('abc',1)],('abc',2))
        with self.assertRaises(ValueError):
            join(report,groups,False)
        report['turns'][-1]['judges']['review']['verdict'] = 'context'
        with self.assertRaises(ValueError):
            join(report,groups,True)

    def test_partial_and_recovery_training_never_widen_transfer(self):
        report,groups=fixture()
        prior, target = report["turns"][1:]
        prior.update(reason="error-context")
        prior["judges"]["review"]["verdict"]="error-context"
        target.update(reason="reviewed-steps",decisions=3,after_error=True,
                      step_review=dict(judge="review",positions=[0],stop=False))
        with self.assertRaises(ValueError):
            join(report,groups,True)
        report["format"]="simulated-training-v1"
        for row in groups[0]:
            row["split"]="train"
        self.assertEqual(join(report,groups)[("abc",1)],("abc",2))
        target.pop("step_review")
        with self.assertRaises(ValueError):
            join(report,groups)

    def test_coverage_and_exclusive_other(self):
        report,_ = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'tags.csv'
            def load(rows):
                path.write_text('session,turn,category\n'+rows)
                return tags(path,report)
            self.assertEqual(load('abc,2,return\nabc,2,reference')[('abc',2)],['reference','return'])
            for invalid in ['abc,1,other','xyz,1,other','abc,2,foo','abc,2,other\nabc,2,return']:
                with self.assertRaises(ValueError):
                    load(invalid)

    def test_overlap_preserves_context_and_distinct_public_state(self):
        train = SimpleNamespace(groups=[[dict(text='SAME')]])
        rows = [dict(session='abc',turn=i,text='same') for i in (0,1)]
        ids = {('abc',0):('abc',0),('abc',1):('abc',2)}
        panel = SimpleNamespace(targets=lambda:rows,original=ids)
        selected,info = select(train,{('train',1):'k1'},panel,{('abc',0):'k1',('abc',1):'k2'},
                               {('abc',0):['other'],('abc',2):['reference']})
        self.assertEqual(len(rows),2)
        self.assertEqual(set(selected),{('abc',1)})
        self.assertEqual(selected[('abc',1)]['turn'],2)
        self.assertEqual(info['same_text_different_input_kept'],1)
        self.assertEqual(info['excluded'][0]['turn'],0)

    def test_tampered_freeze_rejected_before_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            name = 'simulated-conversation-fixture'
            data = dict(variant='twice',totals={},purpose='evaluation',evaluation_sources={name:{}},
                        modules=[name])
            data['groups.jsonl'] = 'incorrect'
            (folder/'inputs.json').write_text(json.dumps(data))
            (folder/'report.json').write_text(json.dumps(dict(totals={})))
            (folder/'groups.jsonl').write_text('[]')
            with self.assertRaisesRegex(ValueError,'Changed groups'):
                Cohort(folder,folder,True)

    def test_same_simulated_speaker_rejected(self):
        a = SimpleNamespace(sessions={'a'},actors={'speaker'})
        b = SimpleNamespace(sessions={'b'},actors={'speaker'})
        with self.assertRaisesRegex(ValueError,'actors'):
            disjoint(a,b)

    def test_binding_to_regenerated_objectives(self):
        from transfer_goals import generate,manifest
        seed = 'unit-test'
        goals = list(generate(seed,4))
        ids = {str(i):dict(family=g['family']) for i,g in enumerate(goals)}
        meta = dict(design='transfer',purpose='evaluation',seed=seed,attempted=dict(sessions=4),
                    families={k:dict(attempted=v) for k,v in manifest(seed,4)['families'].items()})
        items = objectives(json.loads(subprocess.check_output(['node',str(HERE/'serialize-goals.mjs')],
                                                              input=json.dumps(goals).encode())))
        self.assertEqual(len(bind_goals(meta,items,ids)['retained']),4)
        items['0'] = items['1']
        with self.assertRaisesRegex(ValueError,'objective'):
            bind_goals(meta,items,ids)


class Bootstrap(unittest.TestCase):
    def test_clustered_and_multilabel(self):
        rows = [dict(session=sid,turn=i,categories=['reference','return'],base_own=False,
                     candidate_own=sid=='a',base_restored=True,candidate_restored=True)
                for sid,n in [('a',3),('b',1)] for i in range(n)]
        report = summarize(rows)
        pair = 'base_own__candidate_own'
        self.assertEqual(report['all'][pair]['right_minus_left_pp'],75)
        self.assertEqual(report['all'][pair]['bootstrap95_pp'],[0.,100.])
        self.assertEqual(report['all'],report['return'])
        self.assertIsNone(report['other'][pair])
        self.assertIsNone(compare(rows[:3],'base_own','candidate_own')['bootstrap95_pp'])
        with self.assertRaises(ValueError):
            summarize(rows+rows[:1])


if __name__=='__main__':
    unittest.main()
