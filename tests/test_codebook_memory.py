import unittest

import numpy as np
from wirevm import reading
from wirevm.reply import ReplyDecoder, ReplyFields
from wirevm.sop import STR


class CodebookTests(unittest.TestCase):
    def test_cached_literals_and_matrix_match(self):
        enc=ReplyFields(2048,reading.declared_schema())
        cached=enc.value_code(STR,'existing')
        values=['existing',*[str(i) for i in range(1025)]]
        decoder=ReplyDecoder(enc,values)
        self.assertIs(cached,enc.value_code(STR,'existing'))
        self.assertNotIn('literal:1024',enc.atoms)
        ref=enc.value_code(STR,'1024')
        np.testing.assert_array_equal(decoder.matrix[-1].cpu().numpy(),ref)
        self.assertEqual(decoder.strings([ref])[0][0][2],'1024')
