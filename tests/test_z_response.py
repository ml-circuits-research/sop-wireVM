"""Integration checks for the optional E57/E58 extensions from the compact E56 base."""
from unittest import TestCase
from pathlib import Path


class Responses(TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        from wirevm.converse import open_chat
        cls.bot=open_chat('models/toolVSS-e56.zip',strategy='toolVSS')
        p=cls.bot.policy
        with np.load(Path('experiments/e57_affect/affect.npz'),allow_pickle=False) as data:
            p.update(dict(data))
        p['affect_map']={str(w):(str(label),vs.tolist()) for w,label,vs in zip(
            p['affect_words'],p['affect_sign'],p['affect_counts'],strict=True)}
        p['guarded']=np.ones(1)

    def setUp(self):
        self.bot.reset()

    def ask(self,text):
        return self.bot.respond(dict(circuits=self.bot.reader.read([text])))['text']

    def test_facts_can_repeat(self):
        self.ask('My name is Ada.')
        self.assertEqual([self.ask('What is my name?') for _ in range(3)],['Ada.']*3)
        self.assertEqual(self.bot.evidence[0],'u0')

    def test_cue_uses_final_subject(self):
        from wirevm.corpus import multiline
        from wirevm import parse
        from wirevm.tools import appraisal
        import csv
        with open('experiments/e57_affect/contrasts.csv') as f:
            sample=next(csv.DictReader(f))
        sop=multiline(sample['sop'])
        self.bot.respond(dict(circuits=[sop]))
        cue=self.bot.explanation['appraisal']
        self.assertEqual(cue['sign'],sample['gold'])
        self.assertEqual(self.bot.history[cue['subject']].get('head'),'I')
        self.assertIn(cue['word'],[v.lower() for _,v in self.bot.history[cue['clause']].strings()])

    def test_repeated_social_action_is_constrained(self):
        import numpy as np
        from wirevm.tools import moves
        original=self.bot.policy
        try:
            self.bot.policy=dict(names=['event-next','ack'],weights=np.zeros((moves.SIZE,2)),
                                 bias=np.array([1,0]),scales=np.ones(2),guarded=[1])
            first=self.ask('I won a race.')
            second=self.ask('I won a race.')
            self.assertNotEqual(first,second)
            self.assertNotIn('?',second)
            self.assertIn(('event-next','recent wording'),self.bot.explanation['refused'])
        finally:
            self.bot.policy=original
