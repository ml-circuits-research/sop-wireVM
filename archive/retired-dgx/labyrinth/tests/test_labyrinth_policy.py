"""End-to-end learning and rejection tests using real reader circuits cached upstream."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

from wirevm import reading
from wirevm.converse import open_chat
from wirevm.tools.labyrinth import TransitionMiner, Policy, execute, project
from wirevm.tools.labyrinth.bundle import save
from wirevm.tools.labyrinth.mining import bind, licensed, HOLE
from wirevm.tools.labyrinth.policy import program


class LabyrinthPolicyTest(TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, SOP_NLU_SYNTAX_MODEL='en_core_web_sm'):
            reader = reading.Readings('spacy-direct')
        def turn(text,role):
            return project(dict(role=role,texts=[text],circuits=[reader.known[text]]))
        cls.a = turn('I want to sign the contract.','user')
        cls.b = turn('Okay.','assistant')
        cls.history = [cls.a,cls.b,cls.a]
        cls.miner = TransitionMiner()
        cls.miner.add('d1',cls.history)
        cls.miner.add('d2',cls.history+[cls.b])
        cls.obj = cls.miner.finish(2)
        cls.model = Policy(cls.obj)

    def test_fit_and_replay(self):
        r = self.model.plan([self.a])
        self.assertEqual(r['sentences'], ['Okay.'])
        self.assertEqual(execute([self.a], self.model.ops,r['calls']), (['Okay.'],[]))
        self.assertEqual(self.model.plan([self.a],limit=3)['status'],'abstained')
        self.assertEqual(self.model.plan([self.a],target_literal='nonexistent')['status'],'abstained')
        self.assertTrue(self.model.seen('OKAY.'))
        self.assertEqual(self.obj['counts']['triples'],3)
        self.assertAlmostEqual(sum(self.model.actions([self.a]).values()),1.)
        self.assertAlmostEqual(sum(self.model.effects([self.a],'brief').values()),1.)

    def test_no_leakage(self):
        with self.assertRaises(ValueError):
            self.model.check_split('new',self.history)
        with self.assertRaises(ValueError):
            self.model.check_split('d1',self.history[:-1])
        self.model.check_split('new',self.history[:-1])
        self.assertEqual(self.miner.counts['dialogues'],2)
        probe=TransitionMiner()
        probe.add('x',self.history)
        probe.add('y',self.history)
        self.assertEqual(probe.counts['duplicate_dialogues'],1)

    def test_bound_program_and_tamper(self):
        s = next(x for x in self.a.slots if x.value=='contract')
        spec = [0,s.kind,s.path,0]
        ops = [dict(parts=['What kind of '+HOLE+'?'],slot=spec)]
        calls = program(0,True)
        texts, evidence = execute([self.a], ops, calls)
        self.assertEqual(texts,['What kind of contract?'])
        self.assertEqual(evidence[0]['wire'],s.wire)
        with self.assertRaises(ValueError):
            execute([self.a],ops,calls[:-1])
        with self.assertRaises(ValueError):
            execute([self.a],ops,calls[:-1]+['@p5 tool.halt answer=$p1'])
        with self.assertRaises(ValueError):
            execute([self.b],ops,calls)
        with self.assertRaises(ValueError):
            bind([self.a,self.b],[1,*spec[1:]])
        self.assertEqual(bind(self.history,[2,*spec[1:]])['turn'],0)
        self.assertFalse(licensed(['I have 10 years.'],False))

    def test_checkpoint_and_public_api(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ,SOP_NLU_SYNTAX_MODEL='en_core_web_sm'):
            path=Path(tmp)/'tiny.zip'
            save(self.obj,path)
            bot=open_chat(path,strategy='labyrinthVSS')
            user={'circuits':bot.reader.read([self.a.text])}
            result=bot.respond(user)
            self.assertEqual(result['text'],'Okay.')
            self.assertEqual(result['circuits'],bot.reader.read(['Okay.']))
            bot.reset()
            self.assertEqual(bot.respond(user),result)
            self.assertEqual(bot.calls[-1].type,'tool.halt')
            with ZipFile(path) as src:
                meta=src.read('manifest.json')
            with ZipFile(path,'w') as z:
                z.writestr('manifest.json',meta)
                z.writestr('policy.json',b'{}')
            with self.assertRaisesRegex(ValueError,'checksum'):
                Policy.load(path)
