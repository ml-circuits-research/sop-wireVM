"""The clarification record is internal context. No corpus labels or external service."""
import io
import unittest
from pathlib import Path


class OpenTurn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        from experiments.e66_reactions.assemble_reactions import build
        from wirevm.toolvss import ToolChat
        from wirevm.tools.open_turn import Resolver
        cls.bot = ToolChat(io.BytesIO(build('e63')))
        with np.load(Path('experiments/e77_open_turn/without_net.npz'),allow_pickle=False) as archive:
            cls.bot.kb['choice_resolver'] = Resolver(dict(archive))
        cls.data = {'k.a':dict(name='Tonayan',city='Rohnert Park',address="500 Raley's Town Centre"),
                    'k.b':dict(name='Furusato',city='Campbell',address='1651 West Campbell Avenue'),
                    'k.c':dict(name='Hidden',city='Campbell',address='1651 West Campbell Avenue')}

    def setUp(self):
        self.bot.reset()
        self.bot.kb['require_available'] = True
        self.attach()

    def attach(self):
        self.bot.attach_results(self.data,[('k.a','address'),('k.b','city')])

    def say(self,t):
        from wirevm.converse import read_turns
        r = self.bot.respond(read_turns([t],reader=self.bot.reader)[0])
        self.assertTrue(r['text'])
        for w in self.bot.history.values():
            for _,target in w.refs():
                self.assertIn(target,self.bot.history)
        return r['text']

    def start(self):
        self.assertEqual(self.say('What is the city?'),'Which one?')
        self.assertIsNone(self.bot.evidence)
        opened = self.bot.history['u1.issue']
        self.assertEqual(opened.get('request'),'u0')
        self.assertEqual(opened.get('question'),'u1')
        self.assertEqual(opened.all('item'),['k.a','k.b'])

    def test_revision_reuse_lookup(self):
        self.start()
        self.assertEqual(self.say('The first one.'),'Rohnert Park.')
        self.assertEqual(self.bot.evidence,('k.a','city'))
        self.assertEqual(self.say('I meant the second.'),'Campbell.')
        self.assertEqual(self.say('And the address?'),'1651 West Campbell Avenue.')
        self.assertEqual(self.bot.evidence,('k.b','address'))
        self.assertEqual(self.bot.history['u7.issue'].get('evidence'),'u4')
        self.assertEqual(self.bot.history['u3.issue'].get('selected'),'k.a')
        self.assertFalse(any(w.type=='dialog.record' for w in self.bot.history.values()))

    def test_no_implicit_choice(self):
        for text in ['I am the first child.', 'My first job was fun.', 'The first or the second one.',
                     'I do not want the first one.', 'Forget it.']:
            with self.subTest(text=text):
                self.bot.reset()
                self.attach()
                self.start()
                self.say(text)
                self.assertIsNone(self.bot.evidence)
                self.say('The first one.')
                self.assertIsNone(self.bot.evidence)

    def test_reattach_and_reset(self):
        self.start()
        self.attach()
        self.say('The first one.')
        self.assertIsNone(self.bot.evidence)
        self.bot.reset()
        self.attach()
        self.say('Furusato.')
        self.assertIsNone(self.bot.evidence)

    def test_ambiguity_and_provenance(self):
        self.start()
        self.assertEqual(self.say('Furusato.'),'Campbell.')
        self.assertEqual(self.bot.evidence,('k.b','city'))
        self.bot.reset()
        self.bot.attach_results({k:self.data['k.b'] for k in self.data},[('k.a','address'),('k.b','city')])
        self.start()
        self.say('Furusato.')
        self.assertIsNone(self.bot.evidence)

    def test_role_and_unread_guard(self):
        self.start()
        with self.assertRaises(ValueError):
            self.bot.respond(dict(role='assistant'))
        self.assertTrue(self.bot.respond(dict(circuits=[]))['text'])
        self.say('The first one.')
        self.assertIsNone(self.bot.evidence)

    def test_refused_question_does_not_open(self):
        self.bot.kb['rules']=['questions']
        self.assertNotEqual(self.say('What is the city?'),'Which one?')
        self.assertNotIn('u1.issue',self.bot.history)
