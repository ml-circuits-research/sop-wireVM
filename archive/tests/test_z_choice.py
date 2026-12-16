"""Archived feature replay and the packaged E65 alternative use distinct timing semantics."""
import io
from unittest import TestCase
from experiments.e56_policy.archived import ReplayVM
from experiments.e65_choice.assemble_choice import build
from wirevm import parse
from wirevm.toolvss import ToolChat
from wirevm.tools.chat import ChatVM


class ChoiceReplay(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot=ToolChat(io.BytesIO(build()))

    def test_archived_time_marker(self):
        wires=parse(self.bot.reader.read(['I am just passing by.'])[0])
        self.assertIn('when',ReplayVM.event(wires)['gaps'])
        self.assertNotIn('when',ChatVM.event(wires)['gaps'])

    def test_distribution(self):
        self.bot.reset()
        self.bot.respond(dict(circuits=self.bot.reader.read(['Good morning!'])))
        self.assertEqual(self.bot.explanation['act'],'greet')
        self.assertEqual(self.bot.calls[-1].type,'tool.halt')
