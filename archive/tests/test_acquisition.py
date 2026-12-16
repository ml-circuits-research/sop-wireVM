"""Only evidence earned by the current request may advance the local simulation."""
from types import SimpleNamespace
import unittest

from wirevm.reading import Readings
from wirevm.tools.acquisition import Action, other_change
from experiments.local_frames.arena import Arena


class AcquisitionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = "I'm sorry you lost your keys."
        cls.reply = "I'm sorry you found your keys."
        cls.syntax = Readings('rvss').known
        cls.method = ('service','method')

    def scene(self,fields,intervening=''):
        turns = [(self.first,None),(intervening,None),
                 (self.reply,None),('',(self.method,fields,[]))]
        return Arena(turns,self.syntax,False)

    def test_only_new_user_witnesses_are_available_once(self):
        scene = self.scene({'field':'found','prior':'lost'})
        query = Action(self.method,'field')
        self.assertEqual(scene.respond(query,()),2)
        self.assertIsNone(scene.respond(query,(2,)))
        self.assertIsNone(scene.respond(Action(self.method,'prior'),()))
        self.assertIsNone(scene.respond(Action(('other','method'),'field'),()))
        self.assertIsNone(scene.respond(None,()))
        self.assertFalse(scene.correct(query))
        self.assertTrue(scene.correct(Action(self.method,arguments={'field':'found','prior':'lost'})))

    def test_no_echo_ambiguity_or_embedded_match(self):
        self.assertFalse(self.scene({'a':'found'},self.reply).index)
        self.assertFalse(self.scene({'a':'found','b':'found'}).index)
        self.assertEqual(self.scene({'a':'found','b':'found your keys'}).index,{'b':2})
        self.assertFalse(self.scene({'a':'ound'}).index)

    def test_event_ignores_requested_coordinate(self):
        def state(**kw):
            return SimpleNamespace(bindings={self.method:kw})
        query = Action(self.method,'a')
        before = state(a='old',b='kept')
        self.assertFalse(other_change(before,query,state(a='new',b='kept')))
        self.assertTrue(other_change(before,query,state(a='old')))
        self.assertTrue(other_change(before,query,state(a='old',b='kept',c='new')))
        self.assertTrue(other_change(before,query,SimpleNamespace(bindings={})))
