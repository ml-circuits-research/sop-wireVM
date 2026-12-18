import unittest
import numpy as np
from exposure import counts, restore_mix


class CoverageTest(unittest.TestCase):
    def test_one_row_one_vote_per_tool(self):
        gold = np.array([[0,1,1],[0,3,1],[0,5,2],[0,7,0],
                         [1,1,2],[1,5,0],[2,1,1],[2,5,0]])
        self.assertEqual(counts(gold,np.array([True,False,True]),[None,'x','y']),{'x':2,'y':1})
        with self.assertRaisesRegex(ValueError,'STOP'):
            counts(gold[:-1],np.ones(3,bool),[None,'x','y'])

    def test_only_short_training_rows_are_changed(self):
        groups = dict(common=(24,0,1),a=(4,2,2),b=(8,1,1))
        module = np.repeat(np.arange(3), [24,6,9])
        dev = np.zeros_like(module,dtype=bool)
        dev[[25,29,31]] = True
        slots = np.arange(10)
        mapping,quota = restore_mix(module,dev,slots,20,groups)
        self.assertEqual(quota,{'a':4,'b':4})
        self.assertTrue(np.array_equal(mapping[10:],np.arange(10,len(module))))
        self.assertFalse(dev[mapping[slots]].any())
        self.assertEqual(len(np.unique(mapping[slots])),10)
        self.assertTrue(np.array_equal(np.bincount(module[mapping[slots]]),[2,4,4]))
        again,_ = restore_mix(module,dev,slots,20,groups)
        np.testing.assert_array_equal(mapping,again)
        with self.assertRaisesRegex(ValueError,'pool'):
            restore_mix(module,dev,np.append(slots,25),20,groups)


if __name__=='__main__':
    unittest.main()
