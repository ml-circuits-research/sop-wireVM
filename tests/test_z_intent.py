"""Check runtime evidence, not only the standalone CLINC detector."""
from unittest import TestCase
from wirevm.converse import open_chat,read_turns


class IntentPolicy(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot=open_chat('models/toolVSS-e60.zip',strategy='toolVSS')

    def setUp(self):
        self.bot.reset()

    def ask(self,text):
        reply=self.bot.respond(read_turns([text],reader=self.bot.reader)[0])
        self.assertTrue(reply['text'])
        self.assertEqual(self.bot.calls[-1].type,'tool.halt')
        return reply['text']

    def test_indirect_request_uses_persona(self):
        for form in ['What can you do for me?','What are you able to do?']:
            self.bot.reset()
            self.assertEqual(self.ask(form),self.bot.kb['persona']['abilities']['utterance'])
            hint=self.bot.explanation['intent']
            self.assertEqual(hint['action'],'self-abilities')
            self.assertTrue(hint['rows'])
            self.assertGreaterEqual(hint['score'],self.bot.policy['intent_threshold'][0])
            self.assertEqual(self.bot.evidence[:2],('persona','abilities'))

    def test_prior_property_wins(self):
        self.ask('My name is Ada. Your name is Borel.')
        self.assertEqual(self.ask('What is your name?'),'Borel.')
        self.assertNotIn('intent',self.bot.explanation)
        self.assertEqual(self.bot.evidence[2:],('assistant','name'))
        self.assertEqual(self.ask('What is my name?'),'Ada.')

    def test_same_checkpoint_after_reset(self):
        self.ask('Are you a person or a bot?')
        expected=self.bot.explanation['intent']
        self.bot.reset()
        self.ask('Are you a person or a bot?')
        self.assertEqual(expected,self.bot.explanation['intent'])
        self.assertEqual(expected['action'],'self-identity')
