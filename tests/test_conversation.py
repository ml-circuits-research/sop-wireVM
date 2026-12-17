"""The same active tool menu must work with and without dataset flags."""
import os
from pathlib import Path
import subprocess
import sys
import unittest


class ConversationControl(unittest.TestCase):
    def test_lexical_type_needs_agreement_across_all_senses(self):
        from wirevm.tools.role_types import consensus
        types=consensus([
            '  License line',
            '00000001 18 n 03 role 0 Helper 0 visitor 0 000 | definition',
            '00000002 18 n 02 visitor 0 multi_word 0 000 | definition',
            '00000003 06 n 01 role 0 000 | definition',
            '00000004 03 n 01 helper 0 000 | unsupported sense',
        ],{'18':'person','06':'object'})
        self.assertEqual(dict(types),{'visitor':'person','multi word':'person'})
        with self.assertRaises(TypeError):
            types['helper']='person'

    def test_structured_references_without_transcript(self):
        root=Path(__file__).resolve().parents[1]
        editor=root/'experiments/editor'
        env=dict(os.environ,WIREVM_EDITOR_DIALOGUE='1',WIREVM_EDITOR_LITERAL_PARTS='1',WIREVM_EDITOR_WORLD='1',WIREVM_EDITOR_CIRCUITS='1',
                 WIREVM_EDITOR_VERSION='2',WIREVM_EDITOR_VARIATION='1',WIREVM_EDITOR_STATE='1',
                 WIREVM_EDITOR_REFERENCES='1',PYTHONPATH=os.pathsep.join((str(root),str(editor))),
                 DR=os.getenv('DR','../external-data/wirevm'))
        result=subprocess.run([sys.executable,str(editor/'state/control.py'),'--light'],
                              env=env,cwd=root,text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('state-only input and tool bindings OK',result.stdout)

    def test_mixed_session_with_real_readings(self):
        root=Path(__file__).resolve().parents[1]
        editor=root/'experiments/editor'
        env=dict(os.environ,WIREVM_EDITOR_DIALOGUE='1',WIREVM_EDITOR_LITERAL_PARTS='1',WIREVM_EDITOR_WORLD='1',WIREVM_EDITOR_CIRCUITS='1',
                 WIREVM_EDITOR_VERSION='2',WIREVM_EDITOR_VARIATION='1',WIREVM_EDITOR_STATE='1',WIREVM_EDITOR_REFERENCES='1',
                 PYTHONPATH=os.pathsep.join((str(root),str(editor))),DR=os.getenv('DR','../external-data/wirevm'))
        result=subprocess.run([sys.executable,str(editor/'dialogue/smoke.py'),'--fixture'],
                              env=env,cwd=root,text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('15 editor circuits accepted',result.stdout)
