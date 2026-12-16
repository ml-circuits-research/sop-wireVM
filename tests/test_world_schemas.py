"""The imported world schemas and knowledge shards (schemas/worlds/, worlds/) are readable by wirevm.sop."""
import glob
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from wirevm.sop import VAR, SopError, parse, serialize            # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def read(path):
    with open(path, encoding='utf-8') as fh:
        return fh.read()


class WorldSchemas(unittest.TestCase):
    def test_every_world_schema_parses_with_variables(self):
        files = sorted(glob.glob(os.path.join(ROOT, 'schemas', 'worlds', '*', 'schema.sop')))
        self.assertEqual(len(files), 65)
        with_variables = 0
        for path in files:
            with self.subTest(schema=os.path.relpath(path, ROOT)):
                wires = parse(read(path), variables=True)
                self.assertTrue(wires)
                if any(kind == VAR for w in wires for _, kind, _ in w.slots):
                    with_variables += 1
                again = parse(serialize(wires), variables=True)          # what is written reads back the same
                self.assertEqual([(w.id, w.type, w.slots) for w in again], [(w.id, w.type, w.slots) for w in wires])
        self.assertEqual(with_variables, 20)

    def test_a_fact_still_refuses_a_variable(self):
        with self.assertRaises(SopError):
            parse('@a k.animals.animal name=?animal')
        with self.assertRaises(SopError):
            parse('@a k.animals.animal name=?', variables=True)
        self.assertEqual(parse('@a t name=?x', variables=True)[0].slots, [('name', VAR, 'x')])

    def test_a_sample_of_knowledge_shards_parses_as_facts(self):
        worlds = sorted(glob.glob(os.path.join(ROOT, 'worlds', '*', 'shards')))
        self.assertGreater(len(worlds), 40)
        for shards in worlds:
            sample = sorted(glob.glob(os.path.join(shards, '**', '*.sop'), recursive=True))[:2]
            for path in sample:
                with self.subTest(shard=os.path.relpath(path, ROOT)):
                    self.assertTrue(parse(read(path)))


if __name__ == '__main__':
    unittest.main()
