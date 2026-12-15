"""Run after the core-only registry tests. All input syntax comes from stored soplang-nlu readings."""
from unittest import TestCase


class Dialogue(TestCase):
    @classmethod
    def setUpClass(cls):
        from wirevm.dialogue import Session
        cls.session=Session()

    def test_both_owners_and_correction(self):
        from wirevm.dialogue import Session
        bot=Session()
        bot.reply('My name is Nina.')
        bot.reply('Your name is Oscar.')
        self.assertEqual(bot.reply('What is my name?')[0],'Nina.')
        self.assertEqual(bot.reply('What is your name?')[0],'Oscar.')
        bot.reply('Actually, my name is Lucy.')
        self.assertEqual(bot.reply('What is my name?')[0],'Lucy.')
        self.assertEqual(bot.reply('What is your name?')[0],'Oscar.')
        self.assertEqual([w.get('speaker') for w in bot.history.values() if w.type=='dialog.turn'],
                         ['user','assistant']*7)
        facts=[w for w in bot.history.values() if w.type=='dialog.record']
        self.assertEqual([w.get('source') for w in facts],['u0','u2','u8'])
        self.assertEqual([w.get('owner') for w in facts],['user','assistant','user'])
        self.assertTrue(all(i in bot.history for w in bot.history.values() for _,i in w.refs()))

    def test_same_text_different_speakers(self):
        from wirevm.tools.dialogue import machine
        sop=self.session.reader.read(['My name is Nina.'])[0]
        for role in ('user','assistant'):
            vm=machine(self.session.kb,{},sop,0,role)
            fork=vm.fork()
            result=fork.step(fork.call('tool.resolve',source='u0'))
            self.assertEqual(fork.wmem[result[0]].get('owner'),role)
            self.assertFalse(vm.trace)
            self.assertFalse(vm.ctxt)

    def test_nested_attribution(self):
        from wirevm.tools.evidence import document,attribute
        first='The museum is in Rome.'
        last='Ana said that Dan was leaving.'
        text=first+'\n'+last
        spans=[(0,len(first)),(len(first)+1,len(text))]
        graph=document('memory:test',text,spans,self.session.reader)
        a,b=[w.id for w in graph.values() if w.type=='dialog.passage']
        clauses=[k for k in graph[b].all('member') if graph[k].type=='syntax.clause']
        self.assertGreaterEqual(len(clauses),2)
        root=attribute(graph,b,clauses[0],'narrator','asserted')
        sub=attribute(graph,b,clauses[-1],'Ana','reported',root)
        self.assertEqual(graph[sub].get('parent'),root)
        self.assertFalse(any(w.type=='dialog.record' for w in graph.values()))
        with self.assertRaises(ValueError):
            attribute(graph,a,clauses[0],'narrator','asserted')
        with self.assertRaises(ValueError):
            document('memory:test',text,list(reversed(spans)),self.session.reader)

    def test_candidates_are_returned_syntax(self):
        from wirevm.tools.options import start,NAMES
        kb=dict(self.session.kb,options=[(k,vs[0]) for k,vs in self.session.kb['phrases'].items()])
        vm=start(kb,self.session.reader.read(['Hi!'])[0])
        self.assertEqual(len(vm.candidates(NAMES)),1)
        vm.step(vm.call('tool.options',source='u2'))
        choices=vm.candidates(NAMES)
        self.assertEqual(len(choices),len(kb['options']))
        self.assertTrue(all(name=='tool.pick' for name,_ in choices))
        for _,args in choices:
            self.assertTrue(all(vm.wmem[m].type.startswith('syntax.') for m in vm.wmem[args['source']].all('member')))

    def test_strategy_boundary(self):
        from wirevm.converse import open_chat,read_turns
        bot=open_chat(strategy='toolVSS')
        user=read_turns(['Hi!'],reader=bot.reader)[0]
        reply=bot.respond(user)
        self.assertEqual(set(reply),{'text','circuits','sentences','status','wires','drift'})
        self.assertEqual(reply['status'],'complete')
        self.assertEqual(bot.calls[-1].type,'tool.halt')
        self.assertTrue(bot.history)
        bot.reset()
        self.assertFalse(bot.history or bot.calls or bot.entries)
        self.assertEqual(bot.respond(user),reply)
        with self.assertRaises(ValueError):
            bot.respond(dict(user,role='assistant'))
        bot.reset()
        self.assertEqual(bot.respond(user,limit=1)['status'],'abstained')
        self.assertFalse(bot.history)

    def test_route_has_three_choices_independent_of_result(self):
        from wirevm.tools.route import begin,NAMES
        kb=dict(fields=['name'],catalog={'k.a':{'name':'A','city':'A'},'k.b':{'name':'B','city':'B'}})
        for visible in [[('k.a','name')],[('k.a','city')],[('k.a','name'),('k.b','city')]]:
            vm=begin(kb,self.session.reader.read(['What is my name?'])[0],visible)
            vm.step(vm.call('tool.inspect',source='u2'))
            self.assertEqual({k for k,_ in vm.candidates(NAMES)},
                             {'tool.disambiguate','tool.lookup','tool.reuse'})
