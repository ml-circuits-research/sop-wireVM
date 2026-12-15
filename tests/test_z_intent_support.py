"""Compare full and nested feature graphs using actual rVSS readings."""
import io
from unittest import TestCase
from experiments.e63_support.assemble import build
from wirevm import parse
from wirevm.converse import open_chat,read_turns
from wirevm.tools import intent


class ActionSupport(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot=open_chat(io.BytesIO(build()),strategy='toolVSS')

    def setUp(self):
        self.bot.reset()

    def test_supported_reply(self):
        self.bot.respond(read_turns(['Thanks for listening.'],reader=self.bot.reader)[0])
        proof=self.bot.explanation
        self.assertEqual(proof['act'],'thanks')
        self.assertGreater(proof['intent_support']['thanks']['examples'],0)

    def test_competing_intent_does_not_overrule_affect(self):
        self.bot.respond(read_turns(['I am very happy about it.'],reader=self.bot.reader)[0])
        proof=self.bot.explanation
        self.assertEqual(proof['intent']['action'],'thanks')
        self.assertNotIn('thanks',proof['intent_support'])
        self.assertEqual(proof['act'],'positive')

    def test_nonfinite_clause_carries_its_own_links(self):
        rows=self.bot.reader.read(['My wife is helping me.', 'Thanks for helping me.'])
        primary,secondary=[intent.features([parse(s)],explain=True,separate=True).values() for s in rows]
        self.assertIn('link:helping complement me',primary)
        self.assertIn('nonfinite/link:helping complement me',secondary)
        self.assertNotIn('link:helping complement me',secondary)
        for scoped,separate in [(True,False),(False,True)]:
            bot=open_chat(io.BytesIO(build(scoped,separate)),strategy='toolVSS')
            bot.respond(dict(circuits=[rows[0]]))
            self.assertNotEqual(bot.explanation['act'],'thanks')
