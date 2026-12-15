"""Use real checked reader outputs and the small frozen optional scorer."""
from pathlib import Path
import unittest
import numpy as np
from wirevm import parse
from wirevm.reading import Readings
from wirevm.tools import dialogue, source_match

class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with np.load(Path('experiments/e72_support/source.npz'),allow_pickle=False) as m:
            cls.matcher = source_match.Support(m)
        cls.reader = Readings('rvss')

    def observation(self,text,speaker='user'):
        self.assertIn(text,self.reader.known)
        wires = parse(self.reader.known[text])
        turn = dialogue.turn(wires,0,speaker)[0]
        return turn,[wires]

    def test_owner_and_direction(self):
        q,[wires] = self.observation('Do you recall my physician?')
        query = self.matcher.query(wires,q)
        self.assertEqual(query,('user','physician'))
        other = self.observation('Your doctor is David.')
        self.assertEqual(self.matcher.find(query,[other])['status'],'absent')
        for claim in ('My doctor is Clara.','Clara is my doctor.'):
            user = self.observation(claim)
            result = self.matcher.find(query,[other,user])
            self.assertEqual((result['field'],result['value']),('doctor','Clara'))
            self.assertEqual(result['clause'],next(w.id for w in user[1][0] if w.type=='syntax.clause'))

    def test_bot_cannot_supply_a_fact(self):
        text = 'Clara is your doctor.'
        prior = self.observation(text,'assistant')
        self.assertEqual(self.matcher.find(('user','doctor'),[prior])['status'],'absent')
