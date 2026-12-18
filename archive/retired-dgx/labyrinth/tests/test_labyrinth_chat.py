"""Session contract tests with the real archived spacy-direct readings and a stub planner."""
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from wirevm import converse, parse, reading
from wirevm.labyrinthvss import Policy

# Kept upstream in readings/e54-main-spacy-lg.jsonl.gz under reader spacy-direct.
ASK = 'I want to sign the contract.'
REPLY = 'Okay.'


class LabyrinthChatTest(unittest.TestCase):
    def setUp(self):
        cfg = patch.dict(os.environ, SOP_NLU_SYNTAX_MODEL='en_core_web_sm')
        cfg.start()
        self.addCleanup(cfg.stop)
        loader = patch.object(Policy, 'load')
        self.load = loader.start()
        self.addCleanup(loader.stop)
        self.plan = self.load.return_value.plan
        self.plan.return_value = dict(
            status='complete', sentences=[REPLY], calls=['@t1 tool.halt answer=$r1'],
            evidence=[dict(origin='fixture')], explanation=dict(kind='stub'))
        self.bot = converse.open_chat(Path('stub.zip'), strategy='labyrinthVSS')
        self.user, = converse.read_turns([ASK], reader=self.bot.reader)

    def test_session_boundary(self):
        self.load.assert_called_once_with(Path('stub.zip'))
        self.assertEqual(self.bot.strategy, 'labyrinthVSS')
        result = self.bot.respond(self.user, limit=9, sentences=1)
        self.plan.assert_called_once_with(self.bot.history[:1], limit=9, sentences=1)
        circuits = self.bot.reader.read([REPLY])
        self.assertEqual(result, dict(text=REPLY, sentences=[REPLY], circuits=circuits,
                                     wires=len(parse(circuits[0])), drift=0, status='complete'))
        self.assertEqual(self.bot.calls[-1].type, 'tool.halt')
        self.assertEqual(self.bot.evidence, [dict(origin='fixture')])
        self.assertEqual([t.role for t in self.bot.history], ['user', 'assistant'])
        self.bot.reset()
        self.assertFalse(self.bot.history or self.bot.calls or self.bot.evidence or self.bot.explanation)
        self.bot.explain = True
        self.assertEqual(self.bot.respond({'circuits': self.user['circuits']}), result)
        self.assertEqual(self.bot.explanation['executed'], self.plan.return_value['calls'])

    def test_invalid_turn_rejected_before_planning(self):
        sop = self.user['circuits'][0]
        for value in ({'role': 'assistant'}, {'circuits': []}, {'circuits': [None]},
                      {'circuits': [sop + '\n' + sop]}, {'circuits': ['bad sop']},
                      {'circuits': ['@t tool.halt answer=$r']}):
            with self.subTest(keys=value), self.assertRaises(ValueError):
                self.bot.respond(dict(self.user, **value))
        self.plan.assert_not_called()
        self.assertFalse(self.bot.history)
        with self.assertRaisesRegex(ValueError, 'checkpoint'):
            converse.open_chat(strategy='labyrinthVSS')

    def test_no_assistant_state_on_abstention_or_budget_exhaustion(self):
        self.bot.respond(self.user)
        self.plan.return_value.update(sentences=[], calls=[], status='abstained', evidence=[])
        self.assertEqual(self.bot.respond(self.user)['status'], 'abstained')
        self.assertFalse(self.bot.evidence or self.bot.calls)
        result = self.bot.respond(self.user, limit=0)
        self.assertEqual(result, dict(text='', circuits=[], sentences=[],
                                      status='abstained', wires=0, drift=0))
        self.assertEqual([t.role for t in self.bot.history], ['user','assistant','user','user'])
        self.assertEqual(self.plan.call_count, 2)

    def test_no_partial_commit_on_failed_output_reading(self):
        self.plan.return_value['sentences'] = [REPLY, REPLY]
        sop, = self.bot.reader.read([REPLY])
        for circuits in ([sop, None], [sop], [sop, 'bad sop']):
            with self.subTest(circuits=circuits), patch.object(
                    self.bot.reader, 'read', return_value=circuits):
                self.assertEqual(self.bot.respond(self.user)['status'], 'abstained')
        with patch.object(self.bot.reader, 'read', side_effect=reading.ReaderUnavailable()):
            self.assertEqual(self.bot.respond(self.user)['status'], 'abstained')
            self.assertEqual(self.bot.explanation['session_status'], 'output-reader-unavailable')
        self.assertEqual(self.bot.respond(self.user, sentences=1)['status'], 'abstained')
        self.assertEqual([t.role for t in self.bot.history], ['user']*5)
        self.assertFalse(self.bot.evidence)

    def test_no_text_without_calls_or_above_budget(self):
        self.plan.return_value['calls'] = []
        self.assertEqual(self.bot.respond(self.user)['status'], 'abstained')
        self.assertEqual(self.bot.explanation['session_status'], 'missing-trace')
        self.plan.return_value['calls'] = ['@t0 tool.say source=$r1', '@t1 tool.halt answer=$r2']
        self.assertEqual(self.bot.respond(self.user, limit=1)['status'], 'abstained')
        self.assertEqual(self.bot.explanation['session_status'], 'over-budget')
        self.assertEqual([t.role for t in self.bot.history], ['user', 'user'])

    def test_cli_and_interactive_reset(self):
        args = ['converse', '--strategy', 'labyrinthVSS', '--explain']
        with patch.object(sys, 'argv', args), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            converse.main()
        args.extend(['--models', 'stub.zip'])
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, 'argv', args + ['--ask', ASK]), redirect_stdout(out), redirect_stderr(err):
            converse.main()
        self.assertEqual(out.getvalue().strip(), REPLY)
        self.assertEqual(json.loads(err.getvalue())['kind'], 'stub')
        with patch.object(sys, 'argv', args), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            with patch('builtins.input', side_effect=[ASK, '/reset', ASK, EOFError()]):
                converse.main()
        self.assertEqual([len(args.args[0]) for args in self.plan.call_args_list], [1, 1, 1])
