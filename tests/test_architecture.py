"""The two rules of docs/specs/DS/DS30-core-and-tools.md, enforced.

1. The syntactic analysis comes from outside: no module of this repository writes syntax wires; circuits come
   from soplang-nlu through wirevm/reading.py.
2. All processing is in tools (wirevm/tools/): the core manages the machine, searches over variants and
   queries the model; it knows no wire type of the reader and registers no TWire, loader or check. The model
   (wirevm/model.py) is part of the core and names no wire type or key either.
3. No hand-written rule judges a run: no check is registered by default.
"""
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, ROOT)
from wirevm import reading, toy, twires                          # noqa: E402

CORE = ['vm.py', 'twires.py', 'think.py', 'search.py', 'schema.py', 'sop.py', 'kb.py', 'reading.py', 'model.py']


def source(*parts):
    with open(os.path.join(ROOT, 'wirevm', *parts)) as fh:
        return fh.read()


def code(text):
    """The text without docstrings and comments."""
    text = re.sub(r'"""[\s\S]*?"""', '', text)
    return re.sub(r'#[^\n]*', '', text)


class Architecture(unittest.TestCase):
    def test_the_core_names_no_wire_type_of_the_reader(self):
        for name in CORE:
            self.assertNotIn('syntax.', code(source(name)), name)

    def test_the_core_registers_no_tool(self):
        for name in CORE:
            body = code(source(name))
            if name != 'twires.py':
                self.assertIsNone(re.search(r'\bregister(_loader|_check|_in_force|_kind)?\(', body), name)
            self.assertIsNone(re.search(r'from \.tools|import wirevm\.tools', body), name)

    def test_no_hand_written_check_is_registered(self):
        self.assertEqual(twires.CHECKS, [])

    def test_the_model_names_no_key_and_no_wire_type(self):
        body = code(source('model.py'))
        for word in ('syntax', 'subject', 'complement', 'verb', 'head', 'marker', 'vm.num', 'kin.', 'unit'):
            self.assertNotIn(f"'{word}", body, word)

    def test_every_tool_comes_from_the_tools_package(self):
        for spec in twires.TWIRES.values():
            self.assertTrue(spec.run.__module__.startswith('wirevm.tools.') or spec.run.__module__ == 'wirevm.twires',
                            f'{spec.name}: {spec.run.__module__}')          # twires: the generic runner of a pure computation
        for fn in twires.LOADERS + twires.CHECKS + list(twires.IN_FORCE.values()):
            self.assertTrue(fn.__module__.startswith('wirevm.tools.'), fn.__name__)

    def test_nothing_here_writes_syntax_wires(self):
        for folder, _, files in os.walk(os.path.join(ROOT, 'wirevm')):
            for name in files:
                if name.endswith('.py'):
                    with open(os.path.join(folder, name)) as fh:
                        body = code(fh.read())
                    self.assertIsNone(re.search(r"""['"]@?\w* ?syntax\.(clause|nominal|relation|coordination)[ '"]*\w+=""", body), name)

    def test_the_circuit_of_a_problem_is_a_reading(self):
        p = toy.dataset(3, 5)[0]
        self.assertEqual(p['sop'], reading.read([p['text']])[0])
        self.assertIn('syntax.clause', p['sop'])


if __name__ == '__main__':
    unittest.main()
