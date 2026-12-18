from types import SimpleNamespace
from unittest import TestCase
from wirevm.tools.labyrinth.effects_bridge import diagnose


class BridgeTest(TestCase):
    def setUp(self):
        self.rows=[dict(label='A',f='same',g='x'),dict(label='B',f='same',g='y')]
        self.axes=('label','f','g')

    def test_public_only_and_preserve_joint_goals(self):
        info=diagnose(self.axes,self.rows,[],('f','g'),('label',))
        self.assertEqual(info['field'],'label')
        self.assertEqual(info['residual'],('g',))
        self.assertEqual(info['resolved'],('f',))
        self.assertEqual(info['options'],('A','B'))
        self.assertEqual(diagnose(self.axes,self.rows[::-1],[],('f','g'),('label',)),info)
        for public in ((),('f','g')):
            self.assertEqual(diagnose(self.axes,self.rows,[],('f','g'),public)['status'],'no-public-split')

    def test_no_spurious_clarification(self):
        self.assertEqual(diagnose(self.axes,self.rows,[],('f',),('label',))['status'],'ready')
        self.assertEqual(diagnose(self.axes,self.rows,[],(),('label',))['status'],'no-projection')
        self.assertEqual(diagnose(self.axes,self.rows,[('label',('X',))],('g',),('label',))['status'],'empty-snapshot')

    def test_genuine_joint_delivery_and_reject_stale_source(self):
        try:
            from wirevm.tools.effects import EffectIndex,ResultSession
        except ModuleNotFoundError as err:
            if err.name!='wirevm.tools.effects':
                raise
            self.skipTest('requires optional effects component from fcdbc2e')
        import gzip,json
        from pathlib import Path
        from wirevm.tools.labyrinth.effects_bridge import ResidualSession
        with gzip.open(Path(__file__).resolve().parents[1]/'readings/dialogue-rvss.jsonl.gz','rt') as stream:
            archived={row['text']:row['sop'] for row in map(json.loads,stream)}
        surface=SimpleNamespace(renderer=lambda:None,
              _realize=lambda t,default:dict(sop=archived[t],output=t) if t in archived else None)
        bot=SimpleNamespace(kb={},index=0,surfaces=surface,history={})
        session=ResultSession(bot,EffectIndex(self.axes),(),None)
        rows=[dict(label='A',f='Thank you',g='My name is Nina'),
              dict(label='B',f='Thank you',g='Your name is Oscar')]
        session.attach(rows,[])
        nav=ResidualSession(session,public=['label'])
        prompt=archived['What is my name?']
        self.assertEqual(nav.start(prompt,goals=('f','g'))['status'],'clarify')
        self.assertEqual(bot.index,0)
        session.attach(rows[::-1],[])
        self.assertEqual(nav.choose('A')['reason'],'stale-snapshot')
        nav.start(prompt,goals=('f','g'))
        self.assertEqual(nav.choose('Z')['reason'],'unknown-choice')
        self.assertEqual(bot.index,0)
        self.assertEqual(nav.choose('B')['values'],dict(f='Thank you',g='Your name is Oscar'))
        self.assertEqual(bot.index,2)
        self.assertEqual(len(session.calls),8)
