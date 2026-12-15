"""A true persona fact can be irrelevant to the requested person or property."""
from pathlib import Path
import unittest
import numpy as np
from wirevm.tools import chat,toolvss,persona_support
from wirevm.reading import Readings
from wirevm import Refused


class PersonaSupport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = Readings('rvss')
        with np.load(Path('experiments/e75_persona/persona.npz'),allow_pickle=False) as data:
            cls.weights = dict(data)

    def check_name(self,text):
        vm = toolvss.begin(dict(persona_verifier=self.weights),self.reader.known[text],0,machine=chat.ChatVM)
        turn = next(iter(vm.wmem))
        persona_support.check(vm,{'turn':turn},'self-name')
        return vm.proof['persona_check']['act']

    def test_direct(self):
        self.assertEqual(self.check_name('What is your name?'),'self-name')

    def test_other_entity(self):
        with self.assertRaisesRegex(Refused,'another entity'):
            self.check_name("What is your dog's name?")

    def test_unrelated(self):
        with self.assertRaisesRegex(Refused,'lacks persona evidence'):
            self.check_name("What kind of soup do you want?")
