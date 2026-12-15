"""Exercise the optional sign-preserving priority on real reader output."""
import io
from unittest import TestCase
import numpy as np
from wirevm.toolvss import ToolChat
from experiments.e63_support.assemble import build as original
from experiments.e66_reactions.assemble_reactions import build


class ReactionChoice(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference=ToolChat(io.BytesIO(original()))
        cls.current=ToolChat(io.BytesIO(build('e63')))

    def test_only_change_is_the_flag(self):
        self.assertEqual(set(self.current.policy)-set(self.reference.policy),{'tone_prefer'})
        for name,value in self.reference.policy.items():
            if isinstance(value,np.ndarray):
                np.testing.assert_array_equal(value,self.current.policy[name])

    def test_compatible_reaction(self):
        for text,sign,target in [("I was excited at first, but now I'm miserable.",'negative','difficult'),
                                 ('She loves cardboard tunnels.','positive','affection')]:
            circuits=self.reference.reader.read([text])
            for bot in (self.reference,self.current):
                bot.reset()
                self.assertTrue(bot.respond(dict(circuits=circuits))['text'])
                self.assertEqual(bot.explanation['appraisal']['sign'],sign)
                self.assertEqual(dict(bot.policy['tone_families'])[bot.explanation['act']],sign)
            self.assertEqual(self.current.explanation['appraisal']['default'],self.reference.explanation['act'])
            self.assertEqual(self.current.explanation['act'],target)
            self.assertEqual(self.current.explanation['appraisal']['preferred'],target)
