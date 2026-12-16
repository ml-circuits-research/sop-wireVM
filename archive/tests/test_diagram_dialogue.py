import unittest
from dataclasses import replace
from wirevm.reading import Readings
from wirevm.tools.drawing import apply,menu,move,Frame,Scene
from wirevm.tools.drawing_check import issues
from wirevm.tools.drawing_policy import context
from wirevm.tools.drawing_session import Session


class Drawing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader=Readings('rvss')
        cls.nodes=[('Nova','teal'),('Maple','orange'),('Dune','blue'),('Brook','green')]
        cls.query='Draw an arrow from the blue node to Brook.'

    def test_change_just_the_public_answer(self):
        f=Frame(Scene.initial(self.nodes),((self.query,self.reader.read([self.query])[0]),))
        g=replace(f,scene=Scene.initial([('Nova','blue'),('Maple','orange'),('Dune','teal'),('Brook','green')]))
        self.assertEqual(menu(f),menu(g))
        self.assertEqual(context(f,menu(f)),context(g,menu(g)))
        match=move('find',query='blue')
        left,right=[apply(x,match).frame for x in (f,g)]
        self.assertNotEqual(left.found,right.found)
        self.assertEqual(menu(left),menu(right))
        self.assertNotEqual(context(left,menu(left)),context(right,menu(right)))
        self.assertEqual(context(replace(left,found=()),menu(left)),context(replace(right,found=()),menu(right)))

    def test_clarification_correction_and_stable_reference(self):
        for ambiguous in (False,True):
            nodes=list(self.nodes)
            if ambiguous:
                nodes[0]=('Nova','blue')
            s=Session(nodes,self.reader)
            s.submit('Add a new node named Sky.')
            before=s.scene
            trace=s.submit(self.query)
            self.assertEqual(trace[0][0].op,'find')
            if ambiguous:
                self.assertEqual(trace[-1][0].op,'ask')
                self.assertEqual(s.scene,before)
                s.submit('I mean Nova.')
            edge=s.scene.objects[-1]
            self.assertEqual(s.scene.get(edge.start).label,'Nova' if ambiguous else 'Dune')
            self.assertEqual(s.scene.get(edge.end).label,'Brook')
            s.submit('No, change the destination of that arrow to Maple.')
            target=s.scene.get(edge.id).end
            s.submit('Rename Maple to Iris.')
            self.assertEqual(s.scene.get(target).label,'Iris')
            self.assertEqual(s.scene.get(edge.id).end,target)
            self.assertFalse(issues(s.svg))

    def test_end_to_end_and_reject_bad_geometry(self):
        s=Session([('Cedar','teal'),('Harbor','green'),('Dune','purple'),('Brook','red')],self.reader)
        for text in ('Put Cedar and Dune in a group named Hazel.','Draw an arrow from the green node.',
                     'The destination is Cedar.','Label the arrow Iris.','Enlarge Dune.'):
            s.submit(text)
        self.assertEqual(s.scene.get('obj3').size,'large')
        self.assertEqual(s.scene.get('obj5').members,('obj1','obj3'))
        self.assertEqual(s.scene.get('obj6').label,'Iris')
        self.assertFalse(issues(s.svg))
        self.assertTrue(issues(s.svg.replace('data-from="obj2"','data-from="obj1"')))
        self.assertTrue(issues(s.svg.replace('viewBox="0 0','viewBox="-1 0')))

    def test_refuse_invalid_edit_and_unreadable_input(self):
        f=Frame(Scene.initial(self.nodes),((self.query,self.reader.read([self.query])[0]),))
        result=apply(f,move('rename',target='obj1',name='Maple'))
        self.assertEqual(result.status,'conflict')
        self.assertEqual(result.frame,f)
        self.assertEqual(menu(replace(f,messages=(('?',None),))),(move('stop'),))
