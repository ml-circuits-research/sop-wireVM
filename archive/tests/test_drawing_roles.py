"""Menu and scoring may use the SOP analysis but never spelling/position tests on the raw surface."""
from dataclasses import replace
import unittest

from wirevm.reading import Readings
from wirevm.tools.drawing import Frame,Scene,menu,words
from wirevm.tools.drawing_policy import context,graph


class DrawingRoles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text='Draw an arrow from the blue node to Brook.'
        cls.sop=Readings('rvss').read([cls.text])[0]
        cls.frame=Frame(Scene.initial([('Nova','blue'),('Brook','green')]),((cls.text,cls.sop),))

    def test_all_reader_values_available_independent_of_surface(self):
        f=self.frame
        opts=menu(f)
        values={w for _,_,w in words(self.sop) if w.casefold() not in {'nova','brook'}}
        self.assertIn('Draw',values)
        self.assertIn('arrow',values)
        self.assertEqual(values,{c.args['name'] for c in opts if c.op=='node'})
        g=replace(f,messages=(('irrelevant',self.sop),))
        self.assertEqual(opts,menu(g))
        self.assertEqual(context(f,opts),context(g,opts))
        self.assertTrue(all(o.prior==0 for o in context(g,opts).options))

    def test_roles_are_stable_under_wire_permutation(self):
        original=graph(self.sop)
        self.assertTrue(any(paths for word,key,paths in original if word=='brook'))
        self.assertEqual(original,graph('\n'.join(reversed(self.sop.splitlines()))))
