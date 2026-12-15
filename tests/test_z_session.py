"""Session consultation must stay grounded even if the previous reply was social."""
import unittest


class SessionConsult(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from wirevm.reading import Readings
        cls.reader=Readings('rvss')

    def test_controls(self):
        from experiments.e55_session.controls import evaluate
        for label,expected,got,*_ in evaluate(self.reader):
            with self.subTest(case=label):
                self.assertEqual(expected,got)

    def test_no_assistant_injection_and_reset(self):
        from pathlib import Path
        import numpy as np
        from wirevm.converse import open_chat,read_turns
        from wirevm.tools import chat,moves
        bot=open_chat('models/toolVSS-e48.zip',strategy='toolVSS')
        bot.machine=chat.ChatVM
        chat.install(bot.kb,Path('experiments/e53_chat/bank.csv').read_bytes())
        bot.policy=dict(names=['@consult','ack'],weights=np.zeros((moves.SIZE,2)),bias=np.array([1,0]),scales=np.ones(2))
        def ask(t):
            return bot.respond(read_turns([t],reader=bot.reader)[0])['text']
        ask('My name is Ada.')
        self.assertFalse(any(w.type=='dialog.record' for w in bot.history.values()))
        self.assertEqual(ask('What is my name?'),'Ada.')
        self.assertEqual(bot.evidence[0],'u0')
        self.assertIn(bot.evidence[1],bot.history['u0'].all('member'))
        self.assertEqual(bot.evidence[2:],('user','name'))
        bot.reset()
        self.assertNotEqual(ask('What is my name?'),'Ada.')
        self.assertIsNone(bot.evidence)
