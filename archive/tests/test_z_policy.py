"""Offline E56 distribution and independent source checks."""
from unittest import TestCase


class DialoguePolicy(TestCase):
    @classmethod
    def setUpClass(cls):
        from wirevm.converse import open_chat
        cls.bot=open_chat('models/toolVSS-e56.zip',strategy='toolVSS')

    def setUp(self):
        self.bot.reset()

    def ask(self,texts):
        result=self.bot.respond(dict(circuits=self.bot.reader.read(texts)))
        self.assertTrue(result['text'])
        self.assertEqual(self.bot.calls[-1].type,'tool.halt')
        return result['text']

    def test_session_values(self):
        self.ask(['My name is Ada.','Your name is Borel.'])
        self.assertEqual(self.ask(['What is my name?']),'Ada.')
        self.assertEqual(self.bot.evidence[2:],('user','name'))
        self.assertEqual(self.ask(['What is your name?']),'Borel.')
        self.assertEqual(self.bot.evidence[2:],('assistant','name'))
        self.bot.reset()
        self.assertNotEqual(self.ask(['What is my name?']),'Ada.')

    def test_reviewer_eligibility(self):
        import csv
        from wirevm import parse
        from wirevm.corpus import multiline
        from wirevm.tools import utterance
        with open('experiments/e53_chat/review-probes.csv') as f:
            rows=[parse(multiline(r['sop'])) for r in csv.DictReader(f)]
        self.assertFalse(utterance.eligible(rows[0],'bye'))
        self.assertFalse(utterance.eligible(rows[1],'greet'))
        self.assertEqual(utterance.event(rows[2])['tense'],'present')
        self.assertIsNone(utterance.event(rows[3]))
        self.assertTrue(utterance.eligible(rows[6],'greet'))
        self.assertTrue(utterance.eligible(rows[7],'bye'))

    def test_review_archive(self):
        from experiments.e58_replies.assemble import assemble
        from zipfile import ZipFile
        from io import BytesIO
        import numpy as np
        with ZipFile(BytesIO(assemble())) as archive:
            with np.load(BytesIO(archive.read('acts.npz')),allow_pickle=False) as policy:
                self.assertEqual(policy['guarded'].tolist(),[1])
                self.assertIn('affect_words',policy)

    def test_tools_preserve_subject_and_ambiguity(self):
        from wirevm.tools import detail
        from wirevm import parse
        wires=list(map(parse,self.bot.reader.read(['I lost my job.', 'You lost your job.', 'I am not happy.'])))
        self.assertIsNone(detail.argument(wires[1]))
        self.assertIsNone(detail.argument(wires[2]))
        self.assertEqual(detail.bind('I lost my job.',wires[0],'job'),'I lost my {}.')
        self.assertIsNone(detail.bind('I lost my job.',wires[0],'lost'))
        self.assertIsNone(detail.bind('I lost my job. Job?',wires[0],'job'))
