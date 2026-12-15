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
