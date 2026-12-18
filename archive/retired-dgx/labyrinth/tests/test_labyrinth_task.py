"""A supplied, trusted task is separate from guessing the user's goal from language."""
import os
from unittest import TestCase
from unittest.mock import patch

from wirevm import reading
from wirevm.converse import open_chat
from wirevm.tools.labyrinth import project
from wirevm.tools.labyrinth.grounded import Field
from wirevm.tools.labyrinth.task import Task
from experiments.labyrinth_vss.grounded import fit


class TaskTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy=fit()['learned']
        with patch.dict(os.environ,SOP_NLU_SYNTAX_MODEL='en_core_web_sm'):
            r=reading.Readings('spacy-direct')
        cls.user=dict(circuits=[r.known['Okay.']])
        cls.turn=project(cls.user)
        cls.fields=[Field('x', (('A',),('A',)), (('Okay',),('Other',)))]
        cls.args=dict(fields=cls.fields,goals=['x'],options=['Okay','Other'],navigator=cls.policy)

    def test_wait_without_future_choice(self):
        task=Task.create(**self.args)
        result,pending=task.advance(self.turn,16)
        self.assertFalse(task.waiting)
        self.assertTrue(pending.waiting)
        self.assertEqual(result['sentences'],['Which one?'])
        self.assertIn('tool.lab.revise',pending.trace)
        self.assertNotIn('choice=',pending.trace)
        result,done=pending.advance(self.turn,16)
        self.assertIsNone(done)
        self.assertEqual(result['sentences'],['Okay.'])
        self.assertEqual(result['evidence'][0]['version'],1)

    def test_controlled_rollback(self):
        with patch('wirevm.labyrinthvss.Policy.load'):
            bot=open_chat('stub.zip',strategy='labyrinthVSS')
        bot.attach_task(**self.args)
        start=bot.task
        with self.assertRaises(ValueError):
            bot.attach_task(**self.args)
        self.assertEqual(bot.respond(self.user,limit=1)['status'],'abstained')
        self.assertIs(bot.task,start)
        with patch.object(bot.reader,'read',side_effect=reading.ReaderUnavailable()):
            self.assertEqual(bot.respond(self.user)['status'],'abstained')
        self.assertIs(bot.task,start)
        bot.reset()
        self.assertIsNone(bot.task)
        self.assertFalse(bot.history)

    def test_unsupported_choice_keeps_the_question(self):
        opts=dict(self.args,options=['Red','Blue'])
        task=Task.create(**opts)
        _,pending=task.advance(self.turn,16)
        result,same=pending.advance(self.turn,16)
        self.assertIs(same,pending)
        self.assertEqual(result['status'],'abstained')
        with self.assertRaises(ValueError):
            Task.create(**dict(self.args,options=['red','RED']))
