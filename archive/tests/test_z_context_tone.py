"""The tone evidence extractor must not turn a listener, a denial or a question into speaker affect."""
from unittest import TestCase
from wirevm import parse
from wirevm.reading import Readings
from wirevm.tools import context_tone


class TurnEvidence(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader=Readings('rvss')

    def observe(self,*prompts):
        return context_tone.observations([parse(sop) for sop in self.reader.read(list(prompts))])

    def test_scope(self):
        for prompt in ['I am not happy.', 'My wife is sad.', 'Are you happy?', 'Do you have feelings?']:
            with self.subTest(text=prompt):
                self.assertFalse(self.observe(prompt))
        self.assertIn('happy',self.observe('I am happy.'))
        self.assertFalse(self.observe('I am happy.','Are you happy?'))

    def test_final_contrast(self):
        left=self.observe('I was nice, but now I am ashamed.')
        right=self.observe('I was ashamed, but now I am nice.')
        self.assertNotIn('nice',left)
        self.assertNotIn('ashamed',right)
        self.assertTrue(left['ashamed'][2] and right['nice'][2])
        self.assertNotIn('happy',self.observe('I am happy.','I was nice, but now I am ashamed.'))

    def test_conflicting_evidence(self):
        terms=self.observe('I am happy.','I was nice, but now I am ashamed.')
        self.assertIsNone(context_tone.predict(terms,{}))
        cue=context_tone.predict(terms,{'ashamed':-2.0})
        self.assertEqual((cue['sign'],cue['sentence']),('negative',1))
        combined=self.observe('I am happy.')
        combined.update(self.observe('I was nice, but now I am ashamed.'))
        self.assertIsNone(context_tone.predict(combined,{'happy':3.0,'ashamed':-2.0}))
