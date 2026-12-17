"""The same checks apply to facts, arithmetic and stateful operations."""
import tempfile
import unittest
from pathlib import Path

from wirevm.sop import parse
from wirevm.teach.contracts import execute, inspect_contract
from wirevm.tools import editor
from wirevm import VM

ROOT=Path(__file__).resolve().parents[1]


class ContractChecks(unittest.TestCase):
    def test_type_and_action(self):
        result=inspect_contract([ROOT/'schemas/tools/editor.sop',ROOT/'schemas/worlds/editor/drawing.sop'],names=['draw.view','tool.draw-select'])
        self.assertFalse(result['draw.view']['action'])
        self.assertEqual(result['tool.draw-select']['parameters'],[('target','wire')])

    def test_dangling_or_duplicate_slot(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'schema.sop'
            body=(ROOT/'schemas/tools/editor.sop').read_text()
            path.write_text(body.replace('key="target" position=1','key=wrong position=1'))
            with self.assertRaises(ValueError):
                inspect_contract([path], names=['tool.draw-select'])
            path.write_text(body+'\n'+body)
            with self.assertRaises(ValueError):
                inspect_contract([path])

    def test_execute_respects_live_evidence(self):
        vm=VM()
        for w in parse('@q1 vm.num value=3 @q2 vm.num value=2'):
            vm.into_wmem(w,'problem')
        execute(vm,parse('@t1 tool.add a=$q1 b=$q2 @t2 tool.mul a=$r1 b=$q1'))
        self.assertEqual(vm.value('r2'),15)
        for command in ('@t3 tool.add a=$r4 b=$q1','@t3 tool.add a=$q1 a=$q1'):
            with self.assertRaises(ValueError):
                execute(vm,parse(command))
        self.assertEqual(len(vm.trace),2)
