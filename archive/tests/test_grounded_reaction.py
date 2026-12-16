"""Test transformations on actual SOP reader outputs, including nested relations."""
import unittest
from wirevm import parse
from wirevm.reading import Readings
from wirevm.tools import grounded_reaction as tool


class CitedReactions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graphs = Readings('rvss').known

    def test_rejects_changed_owner_predicate_and_object(self):
        ws = parse(self.graphs['I lost my keys.'])
        head = tool.anchor(ws)
        self.assertIsNotNone(head)
        self.assertTrue(tool.verified(ws,head,self.graphs["I'm sorry you lost your keys."]))
        for t in ("I'm sorry you lost my keys.","I'm sorry you found your keys.","I'm sorry you lost your books."):
            with self.subTest(text=t):
                self.assertFalse(tool.verified(ws,head,self.graphs[t]))

    def test_nested_clause_recovered(self):
        ws = parse(self.graphs['I started learning the piano.'])
        self.assertTrue(tool.verified(ws,tool.anchor(ws),self.graphs["It sounds like you started learning the piano."]))

    def test_ineligible_inputs(self):
        for t in ("I did not lose my keys.","Did I lose my keys?","Maybe I lost my keys.",
                  "You lost my keys.","My sister lost my keys.","I lost my keys, but I found them."):
            with self.subTest(text=t):
                self.assertIsNone(tool.anchor(parse(self.graphs[t])))

    def test_correction_cannot_reuse_old_value(self):
        ws = parse(self.graphs['Actually, I found my keys.'])
        root = tool.anchor(ws)
        self.assertTrue(root is None or not tool.verified(ws,root,self.graphs["I'm sorry you lost your keys."]))
