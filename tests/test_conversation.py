"""Dialogue state is opt-in and must not change a previously trained editor."""
import os
from pathlib import Path
import subprocess
import sys
import unittest


class ConversationControl(unittest.TestCase):
    def test_structured_references_without_transcript(self):
        root=Path(__file__).resolve().parents[1]
        editor=root/'experiments/editor'
        env=dict(os.environ,WIREVM_EDITOR_DIALOGUE='1',WIREVM_EDITOR_LITERAL_PARTS='1',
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
        env=dict(os.environ,WIREVM_EDITOR_DIALOGUE='1',WIREVM_EDITOR_LITERAL_PARTS='1',
                 WIREVM_EDITOR_VERSION='2',WIREVM_EDITOR_VARIATION='1',
                 PYTHONPATH=os.pathsep.join((str(root),str(editor))),DR=os.getenv('DR','../external-data/wirevm'))
        result=subprocess.run([sys.executable,str(editor/'dialogue/smoke.py'),'--fixture'],
                              env=env,cwd=root,text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('15 editor circuits accepted',result.stdout)
