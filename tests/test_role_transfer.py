"""Type evidence must be shared and unanimous across independent roles."""
import unittest

from wirevm.tools.role_transfer import ExtendingCodec, UnitVocabulary
from wirevm.tools.value_frames import Codec


class Transfer(unittest.TestCase):
    def test_unanimity_and_distinct_fields(self):
        alias = [((), 'begin_alpha', '04:22'), ((), 'end_alpha', '13:22'),
                 ((), 'begin_beta', '2015-04-05'), ((), 'end_beta', '2015-04-01'),
                 ((), 'only', '03:00'), ((), 'only', '04:22'), ((), 'total', '5')]
        model = UnitVocabulary.learn(alias)
        self.assertEqual(model.shared, {'alpha':'minute','beta':'day'})
        slots = [dict(name=n, is_categorical=False) for n in
                 ('begin_alpha','alpha_beta','new_alpha','newBeta','only','new_only','other_alpha')]
        extra = dict(name='other_alpha',is_categorical=True)
        self.assertEqual(model.extend([dict(slots=slots),dict(slots=[extra])]),
                         {'new_alpha':'minute','newBeta':'day'})

    def test_no_inference_on_mixed_format(self):
        vocab = UnitVocabulary.learn([((), 'x_k','10:00'), ((), 'x_k','never'), ((), 'y_k','11:15')])
        self.assertFalse(vocab.shared)

    def test_no_reading_no_transfer(self):
        codec = ExtendingCodec(Codec({},set(),2019), {'other':'minute'})
        self.assertEqual(codec.links(2, '6 pm', None, '@user'), ())


if __name__ == '__main__':
    unittest.main()
