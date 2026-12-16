"""Bound questions are optional and must cite the actual input participant and predicate."""
import io
from unittest import TestCase
from experiments.e64_questions.assemble import build
from wirevm import parse
from wirevm.converse import open_chat,read_turns
from wirevm.tools import followup


class EventFollowUp(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot=open_chat(io.BytesIO(build()),strategy='toolVSS')

    def setUp(self):
        self.bot.reset()

    def ask(self,text):
        return self.bot.respond(read_turns([text],reader=self.bot.reader)[0])['text']

    def test_licensed_input_and_repetition(self):
        answer=self.ask('I got a new car.')
        self.assertEqual(answer,'What kind of car did you get?')
        proof=self.bot.explanation['followup']
        self.assertEqual([w.type for w in self.bot.calls],['tool.listen','tool.ask-event','tool.say','tool.halt'])
        self.assertEqual(self.bot.history[proof['owner']].get('head'),'I')
        self.assertEqual(self.bot.history[proof['event']].get('verb'),'got')
        self.assertEqual(self.bot.history[proof['argument']].get('head'),'car')
        self.assertFalse(proof['novel'])
        self.assertNotEqual(self.ask('I got a new car.'),answer)

    def test_new_binding(self):
        self.assertEqual(self.ask('I got a cake.'),'What kind of cake did you get?')
        self.assertTrue(self.bot.explanation['followup']['novel'])

    def test_deferral(self):
        texts=['My wife got a new car.','I did not get a new car.',"I'm feeling better.",
               'I got it.','I got a cold.','I started learning the piano.']
        for sop in self.bot.reader.read(texts):
            wires=parse(sop)
            self.assertIsNone(followup.propose(self.bot.kb['followups'],followup.argument(wires),wires))

    def test_request_and_question_contract(self):
        self.ask('Please do not ask me questions.')
        self.assertNotIn('?',self.ask('I got a new car.'))
        wires=parse(self.bot.reader.read(['What kind of car did you get?'])[0])
        self.assertTrue(followup.linked_question(wires,'get','car'))
        self.assertFalse(followup.linked_question(wires,'get','phone'))
        self.assertFalse(followup.linked_question(wires,'read','car'))
