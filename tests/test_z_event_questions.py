"""Dialogue follow-ups on recorded, schema-checked rVSS readings."""
import gzip
import io
import json
from pathlib import Path
from unittest import TestCase

from experiments.e68_roles.assemble_roles import build
from wirevm import parse
from wirevm.tools import argument_roles, event_questions
from wirevm.toolvss import ToolChat


class QuestionEvidence(TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / 'readings/e68-roles-rvss.jsonl.gz'
        with gzip.open(path, 'rt') as stream:
            cls.sop = {row['text']: row['sop'] for row in map(json.loads, stream)}
        cls.strict = ToolChat(io.BytesIO(build()))
        cls.pooled = ToolChat(io.BytesIO(build(pooled=True)))

    def respond(self, bot, text, reset=True):
        if reset:
            bot.reset()
        reply = bot.respond(dict(circuits=[self.sop[text]]))['text']
        self.assertTrue(reply)
        return reply

    def test_argument_evidence(self):
        for bot in (self.strict, self.pooled):
            self.respond(bot, 'I am looking at the moon.')
            self.assertNotIn('elicitation', bot.explanation)
            self.assertEqual(self.respond(bot, 'I am looking for a car.'), 'What type of car are you looking for?')
            self.assertEqual(bot.explanation['elicitation']['structure'], 'looking|for=nominal')
            self.respond(bot, 'I read two books.')
            self.assertNotIn('elicitation', bot.explanation)

    def test_topic_argument(self):
        for text, expected in [('What did you like about it?', False), ('What was your dream about?', True)]:
            flags = argument_roles.mark(parse(self.sop[text]), event_questions.C['request'])
            self.assertEqual(flags['topic'], expected)
        self.assertEqual(self.respond(self.pooled, 'I had a strange dream.'), 'What was it about?')
        self.respond(self.pooled, 'I had a strange dream about a ship.')
        self.assertNotIn('elicitation', self.pooled.explanation)

    def test_restriction_survives_between_turns(self):
        for bot in (self.strict, self.pooled):
            text = 'I got a letter from an old friend.'
            self.assertEqual(self.respond(bot, text), 'What does it say?')
            info = bot.explanation['elicitation']
            self.assertEqual(info['event'], bot.explanation['anchor']['clause'])
            self.assertEqual(info['actor'], bot.explanation['anchor']['subject'])
            self.assertIn(info['event'], info['source'])
            self.assertGreaterEqual(info['matching_contexts'], 2)
            self.respond(bot, 'Please do not ask me questions.')
            self.assertNotIn('?', self.respond(bot, text, reset=False))
            self.assertIn('questions', bot.explanation['rules'])
            self.assertNotIn('elicitation', bot.explanation)
