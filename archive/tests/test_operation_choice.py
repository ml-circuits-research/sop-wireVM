"""Only addressable edits are allowed. No identifier can decide a tie."""
import unittest

from wirevm.tools import discourse as m, obligations as o, operation_choice as choice, trajectory as t


class OperationChoiceTest(unittest.TestCase):
    def setUp(self):
        self.c = m.Contract('s', 'm', ('x',), ('y','z'), False, frozenset())
        self.quotes = {k: ((0,i,i+1,v), (.05,.89,.06)) for i,(k,v) in enumerate(zip('xyz','abc'))}

    def review(self, pairs=(), scores=()):
        links = tuple(m.Link(0,'s','@call',k,v) for k,v in pairs)
        state = m.Position([m.Event(0,links), m.Event(1,())], t.vocabulary())
        return o.inspect(state, self.c, [0.,0.,1.], scores)

    def test_no_unobserved_completion(self):
        review = self.review()
        options = list(choice.variants(self.c, review, self.quotes, 1))
        self.assertEqual([sorted(c.additions) for c in options],
                         [list(keys) for keys in ('x','xy','xz','xyz')])
        self.assertEqual(len(set(len(c.features) for c in options)), 1)
        self.quotes['x'] = (None,(.9,.9,.1))
        self.assertEqual(list(choice.variants(self.c,review,self.quotes,1)), [])
        self.assertEqual(choice.best([],[]), (None,0.))

    def test_immutable_parent_and_ties(self):
        review = self.review([('x','fixed')],[1.])
        cs = list(choice.variants(self.c,review,self.quotes,1))
        self.assertEqual(cs[0].arguments, {'x':'fixed'})
        self.assertEqual(cs[-1].arguments, {'x':'fixed','y':'b','z':'c'})
        self.assertEqual(choice.best(cs,[.8]*4), (cs[0],.8))
        self.assertEqual(choice.best(cs,[.4,.9,.9,.3]), (None,0.))
        self.assertEqual(choice.best(cs,[.4,.8,.9,.3]), (cs[2],.9))

    def test_optional_conflict_requires_a_witness(self):
        review = self.review([('x','a'),('y','b'),('y','c')],[1.,1.,1.])
        self.assertEqual(review.holes, ('y',))
        self.assertEqual(len(list(choice.variants(self.c,review,self.quotes,1))), 2)
        del self.quotes['y']
        self.assertEqual(list(choice.variants(self.c,review,self.quotes,1)), [])

    def test_no_unrelated_arguments_or_future_addresses(self):
        review = self.review()
        for k,quote in [('w',(0,0,1,'w')), ('x',(2,0,1,'a')), ('x',(0,0,2,'a'))]:
            choices = dict(self.quotes)
            choices[k] = quote, (.1,.8,.1)
            with self.assertRaises(ValueError):
                list(choice.variants(self.c,review,choices,1))


if __name__=='__main__':
    unittest.main()
