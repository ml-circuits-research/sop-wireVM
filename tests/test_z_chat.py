"""Forced calls test tool behavior separately from any policy score."""
import unittest
from pathlib import Path
import numpy as np

TEXTS=['I lost my job.', 'You lost your job.', 'I won a race.', 'I worked in Paris yesterday.',
       'No advice please.', 'Please do not ask me questions.', 'Hi!', 'Goodbye!', 'Who are you?',
       'I won a race yesterday.', 'I am happy.', 'I am not happy.', 'What is your name?']


class ChatTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from wirevm.converse import open_chat
        from wirevm.tools import chat
        cls.bot=open_chat('models/toolVSS-e48.zip',strategy='toolVSS')
        chat.install(cls.bot.kb,Path('experiments/e53_chat/bank.csv').read_bytes())
        cls.bot.machine=chat.ChatVM

    def setUp(self):
        self.bot.reset()

    def use(self,text,*acts):
        from wirevm.tools import moves
        self.bot.policy=dict(names=acts,weights=np.zeros((moves.SIZE,len(acts)),dtype=np.int8),
                             bias=-np.arange(len(acts)),scales=np.ones(len(acts)))
        return self.bot.respond(dict(circuits=self.bot.reader.read([text])))

    def test_reflection_and_fallback(self):
        self.assertEqual(self.use(TEXTS[0],'reflect')['text'],TEXTS[1])
        self.assertTrue(self.use('Hi!','reflect')['text'])
        self.assertEqual(self.bot.explanation['act'],'ack')
        self.assertTrue(self.bot.respond(dict(circuits=[None]))['text'])

    def test_event_slots_and_composition(self):
        out=self.use('I won a race.','join:positive:event-how')
        self.assertEqual(len(out['circuits']),2)
        self.assertEqual(len(out['sentences']),2)
        self.assertEqual(self.bot.explanation['anchor']['predicate'],'won')
        self.assertIn('tool.join',[a.type for a in self.bot.calls])
        out=self.use(TEXTS[3],'event-where','event-when','ack')
        self.assertEqual(self.bot.explanation['act'],'ack')
        self.assertNotIn('?',out['text'])
        self.assertNotIn('?',self.use('I am not happy.','event-why')['text'])

    def test_requests_persist_and_reset(self):
        self.use(TEXTS[4],'listen')
        self.assertIn('advice',self.bot.kb['rules'])
        self.use(TEXTS[5],'ack')
        self.assertNotIn('?',self.use('I won a race.','event-how','ack')['text'])
        self.assertNotIn('?',self.bot.respond(dict(circuits=[]))['text'])
        self.bot.reset()
        self.assertIn('?',self.use('I won a race.','event-how')['text'])

    def test_social_and_facts(self):
        for prompt,a,op in [('Hi!','greet','greet'),('Goodbye!','bye','farewell'),
                            ('Who are you?','self-identity','persona'),('What is your name?','self-name','persona')]:
            out=self.use(prompt,a)
            self.assertIn('tool.'+op,[c.type for c in self.bot.calls])
            self.assertTrue(out['text'])
        self.assertEqual(self.bot.evidence,('persona','name','toolVSS'))
