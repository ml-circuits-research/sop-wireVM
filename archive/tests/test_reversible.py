"""Byte code invariants without requiring evaluation data or a GPU."""
import unittest
import numpy as np
from experiments.e34_reversible.literal import ByteCode


class LiteralCodeTests(unittest.TestCase):
    def test_round_trip(self):
        encode,decode=ByteCode(2048).encode,ByteCode(2048).decode
        for s in ('','a','A','café','漢字','🚀','abc\x00def','1234567890123'):
            y=encode(s)
            self.assertEqual(set(y),{-1,1})
            self.assertEqual(s,decode(y))
            self.assertEqual(s,decode(y*.13))
        with self.assertRaises(ValueError):
            encode('🚀'*4)

    def test_corruption(self):
        code=ByteCode(2048)
        y=code.encode('unexpected')
        y[::11]*=-1
        self.assertEqual('unexpected',code.decode(y))
        y[code.axes[:128]]=code.table[0,127]
        self.assertIsNone(code.decode(y))
        with self.assertRaises(ValueError):
            ByteCode(2001)
