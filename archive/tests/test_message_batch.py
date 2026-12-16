import unittest

from wirevm.sop import parse, REF
from wirevm.tools.message_batch import observation


class MessageBatch(unittest.TestCase):
    def test_renames_inside_a_message_only(self):
        first = ('one', '@x item part=$y part=$y origin=$prior\n@y body text="one"')
        second = ('two', '@x item part=$y\n@y body text="two"')
        text, graph = observation([first,second])
        self.assertEqual(text,'one two')
        a,b,c,d = parse(graph)
        self.assertEqual(len({w.id for w in (a,b,c,d)}),4)
        self.assertEqual(a.all('part'),[b.id,b.id])
        self.assertEqual(a.refs()[-1],('origin','prior'))
        self.assertEqual(c.slots,[('part',REF,d.id)])
        self.assertEqual([b.get('text'),d.get('text')],['one','two'])
        self.assertEqual([w.get('text') for w in parse(observation([second,first])[1]) if w.strings()],
                         ['two','one'])

    def test_single_input_unchanged_and_empty_batch_rejected(self):
        message = ('hello',None)
        self.assertIs(observation([message]),message)
        with self.assertRaises(ValueError):
            observation([])
