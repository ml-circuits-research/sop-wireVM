from decimal import Decimal
import unittest
from wirevm.tools.observed_values import additional, evidence, observed_key


class ObservedValues(unittest.TestCase):
    def test_decimal(self):
        self.assertEqual(list(evidence('It is 3.7.')), [observed_key('3.70')])
        self.assertEqual(list(evidence('Costs $-0.008.')), [('decimal',Decimal('-0.008'))])
        for msg in ('003.0', '300', '1.3.4', '16,123.4', 'X1.30', '4.0Z', '100'):
            self.assertFalse(list(evidence(msg)), msg)
        self.assertNotIn(observed_key('4.0'), list(evidence('3.9999')))

    def test_explicit_clock(self):
        for value,surface in [('00:07','12:07 a.m.'),('12:07','12:07PM'),('23:59','11:59 p.m.'),
                              ('09:13','9:13am'),('17:19','5:19 pm')]:
            self.assertEqual([observed_key(value)],list(evidence(surface)))
        for msg in ('17:19', '12:65am','00:23pm', '13:00 pm','4:01important', 'x5:40pm'):
            self.assertFalse(list(evidence(msg)), msg)
        self.assertIsNone(observed_key('24:00'))

    def test_all_compatible_rows_and_prior_disclosure(self):
        rows = [dict(k='3.70', m='12:45', t='a'),dict(x='3.7000',m='12:45',t='b')]
        o = dict(rows=rows,visible=[])
        keys = set('kmxt')
        self.assertEqual(additional(o,keys,'3.7 and 12:45pm'), {'m':'minute'})
        o['visible'] = [('t',('a',))]
        self.assertEqual(additional(o,keys,'3.7 and 12:45pm'), {'m':'minute','k':'decimal'})
        o['visible'].append(('k',('3.70',)))
        self.assertEqual(additional(o,keys,'3.7'), {})
        o['visible'] = [('t',('z',))]
        self.assertEqual(additional(o,keys,'3.7 and 12:45pm'), {})

    def test_direction_is_limited_by_evidence(self):
        from wirevm.tools.observed_values import redirected
        obs = dict(service='s', rows=[dict(x='a',y='b'),dict(x='c')])
        steps = [('another',dict(y='b')), ('s',dict(x='c',y='wrong'))]
        self.assertEqual(redirected(obs, 'ok', steps, {'x','y'}), (set(),{'x'}))
        self.assertEqual(redirected(obs, 'ok?', steps, {'x','y'}), ({'x','y'},{'x'}))
        self.assertEqual(redirected(obs, 'ok', steps, {'y'}), (set(),set()))
        self.assertEqual(redirected(obs, 'ok', [], {'x'}), (set(),set()))
