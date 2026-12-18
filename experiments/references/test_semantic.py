"""Pure checks. No network, models or paid evaluation."""
import unittest
from semantic import annotate,assess,digest

class AnnotationTests(unittest.TestCase):
    def test_direct(self):
        self.assertEqual(annotate("x",dict(x="PP",y="PP",z="II"),[],[]),("expand",["x","y"],["z"]))
        self.assertEqual(annotate("x",dict(x="PP",y="IP"),["y"],["y"]),("keep",["x"],[]))
        self.assertEqual(annotate("x",dict(x="PP"),["y"],["y"]),("expand",["x","y"],[]))

    def test_open_replacement(self):
        self.assertEqual(annotate("x",dict(x="II",y="PP"),[],[]),("reject",[],["x"]))
        self.assertEqual(annotate("x",dict(x="II",y="PP"),["y"],[]),("replace",["y"],["x"]))
        self.assertEqual(annotate("x",dict(x="II"),["z"],["z"]),("replace",["z"],["x"]))
        self.assertEqual(annotate("x",dict(x="IP"),["z"],[]),("review",[],[]))
        self.assertEqual(annotate("x",dict(x="IP"),["z"],["z"]),("partial",["z"],[]))

    def test_state(self):
        def call(k):return dict(type='tool.dialog-reply',args=dict(source='user',choice='speech.'+k))
        base=dict(source='source',session='example',turn='0')
        book=dict(x='one',y='two',z='three')
        a=dict(**base,sha256=digest(b'sample'),original='x',accepted_groups='y',rejected_groups='x')
        r=dict(**base,text='sample',gold_response='one',gold_calls=[call('x')],calls=[call('y')],response='two',
               error=None,stateEqual=True,altered=False)
        self.assertEqual(assess(r,a,book),'accepted')
        self.assertEqual(assess(dict(r,calls=r['gold_calls'],response='one'),a,book),'rejected')
        self.assertEqual(assess(dict(r,response='three',calls=[call('z')]),a,book),'unknown')
        self.assertEqual(assess(dict(r,stateEqual=False),a,book),'invalid')
        self.assertEqual(assess(dict(r,altered=True),a,book),'invalid')
        self.assertEqual(assess(dict(r,error='rejected'),a,book),'invalid')
        self.assertEqual(assess(dict(r,calls=[call('x'),call('y')]),a,book),'outside')
        with self.assertRaises(AssertionError):assess(dict(r,text='other'),a,book)
        with self.assertRaises(AssertionError):assess(dict(r,turn='1'),a,book)

if __name__=='__main__':unittest.main()
