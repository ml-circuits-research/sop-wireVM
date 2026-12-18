import unittest,itertools,random
import numpy as np
from tuples import rank,shuffled_edges

class TupleTests(unittest.TestCase):
    def test_product(self):
        rng=random.Random(731)
        for n in range(5):
            choices=[sorted([(rng.randrange(4),i) for i in range(rng.randrange(1,8))],key=lambda p:(-p[0],p[1])) for _ in range(n)]
            reference=sorted((-sum(s for s,_ in row),tuple(v for _,v in row)) for row in itertools.product(*choices))
            for i,(_,want) in enumerate(reference,1):
                self.assertEqual(rank(choices,want),i if i<=8 else None)
    def test_control(self):
        classes=np.array([[0,1,1,2,2],[0,1,1,2,2]])
        edges=np.array([[0,0,0,5,5,5],[1,2,4,6,7,8],[0,1,1,1,2,2]])
        out=shuffled_edges(edges,classes,np.arange(2),np.array([5,4]))
        self.assertEqual(out[1].tolist(),[2,1,4,7,6,8])
        np.testing.assert_array_equal(out[[0,2]],edges[[0,2]])
    def test_future(self):
        with self.assertRaises(AssertionError):shuffled_edges(np.array([[0],[2],[1]]),np.array([[1,1,1]]),np.array([0]),np.array([2]))

if __name__=='__main__':unittest.main()
