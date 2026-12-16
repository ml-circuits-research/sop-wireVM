"""Run the learned abstention model on original rVSS readings without network access."""
import gzip
import io
import json
from pathlib import Path
from unittest import TestCase
import numpy as np

from wirevm.toolvss import ToolChat
from experiments.e69_reaction_evidence.assemble_evidence import parent,build


class SupplementalReaction(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.control=ToolChat(io.BytesIO(parent('e63')))
        cls.fitted=ToolChat(io.BytesIO(build()))
        path=Path(__file__).resolve().parents[1]/'readings/e69-reactions-rvss.jsonl.gz'
        with gzip.open(path,'rt') as f:
            cls.sop={r['text']:r['sop'] for r in map(json.loads,f)}

    def compare(self,sentences):
        result=[]
        for bot in (self.control,self.fitted):
            bot.reset()
            row=bot.respond(dict(circuits=[self.sop[s] for s in sentences]))
            self.assertTrue(row['text'])
            self.assertTrue(all(row['circuits']))
            result.append(row['text'])
        return result

    def test_estimator_keeps_the_original_policy(self):
        for key,value in self.control.policy.items():
            if isinstance(value,np.ndarray):
                np.testing.assert_array_equal(self.fitted.policy[key],value)
        self.assertEqual(self.fitted.policy['reaction_weights'].dtype,np.int8)

    def test_reviewable_reaction(self):
        self.assertEqual(self.compare(["I've been thinking about starting a clothing business."]),
                         ['Really?', 'That sounds like a great idea!'])
        proof=self.fitted.explanation['reaction']
        self.assertEqual(proof['action'],self.fitted.explanation['act'])
        self.assertEqual(proof['previous'],self.control.explanation['act'])
        self.assertGreaterEqual(proof['probability'],proof['threshold'])
        self.assertTrue(proof['terms'])
        self.assertTrue(all(t['examples']>=5 and t['contribution']>0 for t in proof['terms']))

    def test_preserves_existing_evidence_and_user_boundaries(self):
        for text in ["I was excited at first, but now I'm miserable.",'I am not happy.','I lost my job.']:
            a,b=self.compare([text])
            self.assertEqual(a,b)
            self.assertNotIn('reaction',self.fitted.explanation)
        self.assertEqual(self.compare(['My name is Ada.','Your name is Borel.','What is my name?']),['Ada.','Ada.'])
        self.assertNotIn('reaction',self.fitted.explanation)
