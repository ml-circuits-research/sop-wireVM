"""Offline rVSS fixtures. These tests verify tool contracts separately from policy quality."""
from unittest import TestCase


class Conversation(TestCase):
    @classmethod
    def setUpClass(cls):
        from wirevm.converse import open_chat
        from wirevm.tools import conversation
        cls.bot=open_chat(strategy='toolVSS')

    def start(self,*texts,history=None):
        from wirevm import VM,serialize
        from wirevm.tools import toolvss,conversation
        graph={}
        for i,sop in enumerate(self.bot.reader.read(texts)):
            VM(ctxt=graph,name=f's{i}').remember(sop)
        return toolvss.begin(self.bot.kb,serialize(graph.values()),index=2,history=history,
                             machine=conversation.ConversationVM)

    def test_emotion_evidence(self):
        for text,sign,why in [('I am happy.','positive','explicit'),('I feel terrible.','negative','explicit'),
                              ("I'm not sad.",'unknown','negated'),('Are you happy?','unknown','nonstatement'),
                              ('My wife is sad.','unknown','different-owner')]:
            vm=self.start(text)
            vm.step(vm.call('tool.assess',source='u2'))
            info,=vm.proof['affect']
            self.assertEqual((info['sign'],info['reason']),(sign,why))
            self.assertEqual(len(vm.candidates(['tool.present'])),len(self.bot.kb['phrases']))
            if why!='nonstatement':
                self.assertEqual(info['total'],info['positive']+info['negative']+info['other'])
                self.assertIn(info['clause'],vm.wmem)
        vm=self.start('I am happy but I am sad.')
        cue,*_=vm.step(vm.call('tool.assess',source='u2'))
        self.assertEqual(vm.wmem[cue].get('sign'),'mixed')

    def test_legal_choices_before_and_after(self):
        from wirevm.tools.conversation import NAMES
        from wirevm import VM
        vm=self.start('Mia owns Rex.','Rex is a poodle.','Who owns a mammal?')
        for command in ['tool.infer','tool.answer','tool.say','tool.halt']:
            self.assertEqual(vm.candidates(NAMES),VM.candidates(vm,NAMES))
            args,=[a for k,a in vm.candidates(NAMES) if k==command]
            vm.step(vm.call(command,**args))
        self.assertEqual(vm.proof['reasoning']['bindings'],['Mia'])
        self.assertTrue(vm.halted)

    def test_no_assistant_premise(self):
        from wirevm import Refused
        from wirevm.tools.dialogue import turn
        for role,expected in [('assistant','unknown'),('user','supported')]:
            history={w.id:w for w in turn(self.bot.reader.read(['Rex is a poodle.'])[0],0,role)}
            vm=self.start('Is Rex a mammal?',history=history)
            wid,=vm.step(vm.call('tool.infer',source='u2'))
            self.assertEqual(vm.wmem[wid].get('status'),expected)
            if expected=='unknown':
                with self.assertRaises(Refused):
                    vm.step(vm.call('tool.answer',source=wid))

    def test_conflict_is_not_a_no(self):
        from wirevm import Refused
        vm=self.start('Rex is a poodle.','Rex is not a mammal.','Is Rex a mammal?')
        wid,=vm.step(vm.call('tool.infer',source='u2'))
        self.assertEqual(vm.proof['reasoning']['status'],'conflict')
        with self.assertRaises(Refused):
            vm.step(vm.call('tool.answer',source=wid))

    def test_source_of_nominal(self):
        vm=self.start('I started learning the piano.')
        items=vm.step(vm.call('tool.topics',source='u2'))
        wid,=[key for key in items if vm.wmem[key].get('frame')=='kind']
        result,=vm.step(vm.call('tool.expand',source=wid))
        self.assertEqual(vm.proof['source'][1],'piano')
        self.assertEqual(vm.wmem[result].get('text'),'What kind of piano?')
        self.assertTrue(self.bot.surfaces.get('What kind of piano?'))

    def test_no_reply_keeps_only_input(self):
        from wirevm.converse import open_chat
        bot=open_chat(strategy='toolVSS')
        bot.keep_unanswered=True
        self.assertEqual(bot.respond({'circuits':bot.reader.read(['Rex is a poodle.'])},limit=0)['status'],
                         'abstained')
        self.assertEqual(bot.history['u0'].get('speaker'),'user')
        self.assertNotIn('u1',bot.history)
        self.assertIsNone(bot.previous[1])
        self.assertEqual(bot.index,2)
        self.assertFalse(any(w.type in ('dialog.record','dialog.ready') for w in bot.history.values()))
        vm=self.start('Is Rex a mammal?',history=bot.history)
        vm.step(vm.call('tool.infer',source='u2'))
        self.assertEqual(vm.proof['reasoning']['status'],'supported')

    def test_audit_preserves_reply(self):
        from wirevm.converse import open_chat
        bot=open_chat(strategy='toolVSS')
        inp={'circuits':bot.reader.read(['I am happy.'])}
        plain=bot.respond(inp)
        bot.reset()
        bot.explain=True
        self.assertEqual(bot.respond(inp),plain)
        self.assertTrue(bot.explanation['decisions'])
