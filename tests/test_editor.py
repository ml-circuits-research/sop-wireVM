"""Execution tests on fixed readings. The tests provide calls, never parser output."""
import subprocess
import unittest
import gzip
import json
from pathlib import Path
from wirevm.sop import parse, serialize
from wirevm.tools.editor import ALLOWED, PUBLIC, Canvas, Session, Refused

CREATE = 'Add a red star named Sun and connect it to Cloud.'
ASK = 'Draw an arrow from the blue node.'
DATA = 'Plot North 12 and South 23.'
COORD = 'At 50 and 60, width 200 and height 120.'


def call(vm, op, **kv):
    return vm.step(vm.call('tool.'+op if op.startswith('dialog-') else 'tool.draw-'+op,**kv))


def close(vm):
    if vm.trace[-1].type=='tool.draw-export':
        call(vm,'check',image=vm.events[-1].id)
    elif vm.revision!='rev':
        key,=call(vm,'render',revision=vm.revision)
        call(vm,'check',image=key)
    vm.step(vm.call('tool.halt',answer=vm.events[-1].id))
    return vm.finish()


class EditorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The live reader cache is versioned and must not override the fixed test inputs.
        fixture = Path(__file__).resolve().parents[1] / 'readings' / 'editor.jsonl.gz'
        with gzip.open(fixture, 'rt') as stream:
            cls.readings = {r['text']: r['sop'] for r in map(json.loads, stream) if r['reader'] == 'rvss'}
        cls.start = Session.start(Canvas.initial([('Cloud','blue'),('Gate','green'),('Hub','grey')]))

    def one(self,text=CREATE,s=None):
        return (s or self.start).begin(self.readings[text])


    def test_two_people_one_role_and_no_phantom_read(self):
        import csv
        with open(Path(__file__).with_name('relations.csv')) as source:
            a,b,c,d,e,f=[r['syntax'] for r in csv.DictReader(source)]
        def relation(v,fresh):
            party,=call(v,'dialog-relate',parent='party.user',role='literal.friend',
                        kind='fresh.person' if fresh else 'kind.person')
            return party
        def field(v,who,name):
            return call(v,'dialog-field',subject=who,field='field.'+name)[0]
        def store(v,who,name,value):
            call(v,'dialog-write',address=field(v,who,name),value='literal.'+value)
            return Session.load(close(v).dump())
        def ask(s):
            v=s.begin(b)
            result,=call(v,'dialog-read',address=field(v,relation(v,False),'city'))
            call(v,'dialog-report',finding=result)
            return Session.load(close(v).dump()),v.wmem[result].get('status')
        empty,status=ask(self.start)
        self.assertEqual((empty.world.entities,status),((),'unknown'))
        v=empty.begin(f)
        first=store(v,relation(v,True),'name','Ada')
        v=first.begin(a)
        both=store(v,relation(v,True),'name','Vera')
        self.assertEqual(len(both.world.entities),2)
        self.assertEqual({r[1:] for r in both.world.entities},{('user','friend')})
        self.assertEqual(len({r[0] for r in both.world.entities}),2)
        v=both.begin(d)
        vera=call(v,'dialog-find',mention='literal.Vera')[0]
        saved=store(v,vera,'city','Milan')
        waiting,status=ask(saved)
        self.assertEqual(status,'ambiguous')
        self.assertEqual(set(waiting.world.clarification[1]),{r[0] for r in saved.world.entities})
        v=waiting.begin(c)
        _,at=call(v,'dialog-pick',choice='literal.Vera')
        result,=call(v,'dialog-read',address=at)
        call(v,'dialog-report',finding=result)
        final=close(v)
        self.assertEqual(v.response,'Milan.')
        self.assertFalse(final.world.clarification)
        v=final.begin(e)
        entity,binding=call(v,'dialog-resolve',mention='literal.her')
        self.assertEqual(v.wmem[entity].get('key'),final.world.topic)
        self.assertEqual(final.world.current()[final.world.topic,'name'].value,'Vera')
        v=first.begin(f)
        same=store(v,relation(v,True),'name','Ada')
        v=same.begin(f)
        person,=call(v,'dialog-find',mention='literal.Ada')
        self.assertEqual(v.wmem[person].get('key'),'*')

    def test_every_live_tool_on_portable_programs(self):
        seen=set()
        with gzip.open(Path(__file__).with_name('editor-programs.jsonl.gz'),'rt') as cases:
            for row in map(json.loads,cases):
                v=Session.load(row['beforeSOP']).begin(' || '.join(row['input']))
                for w in parse(row['gold']):
                    v.step(w)
                state=close(v)
                self.assertEqual(v.response,row['response'])
                self.assertEqual(state.dump(),Session.load(state.dump()).dump())
                seen.update(w.type for w in v.trace)
        self.assertEqual(seen,ALLOWED)

    def test_multiword_literal_evidence(self):
        from wirevm.tools.editor import perception
        syntax='@x1 syntax.nominal head="group Flint" @x2 syntax.nominal head="201, Payment -274" @x3 syntax.nominal head="Flint"'
        old={w.id:w for w in perception(syntax,0)}
        self.assertNotIn('literal.Payment',old)
        new={w.id:w for w in perception(syntax,0,literal_parts=True)}
        self.assertEqual(new['literal.group_20Flint'].get('text'),'group Flint')
        self.assertIn('literal.201',new)
        self.assertIn('literal._2d274',new)
        self.assertNotIn('literal.274',new)
        self.assertEqual(new['literal.Flint'].get('source'),'evidence.Flint')
        self.assertEqual(len(new['evidence.Flint'].all('source')),2)
        self.assertEqual(new['literal.Payment'].get('source'),new['literal.201'].get('source'))

    def test_only_explicit_wires_supply_features(self):
        from wirevm.tools.editor_policy import Representation
        first=self.one(CREATE)
        other=self.one(CREATE,Session.start(Canvas.initial([('Sun','blue'),('New','green'),('Blank','grey')])))
        a,b=[Representation(v.state,v.messages) for v in (first,other)]
        self.assertNotEqual(a.features,b.features)
        self.assertEqual(a.features[len(first.state):],b.features[len(other.state):])
        self.assertIn('literal.Sun',a.handles)

    def test_decisions_see_only_executed_prefix(self):
        from wirevm.tools.editor_policy import Representation, demonstration, S, OPS, SLOTS
        v = self.one()
        rep = Representation(v.state, v.messages)
        self.assertNotIn('obj4', rep.address)
        self.assertNotIn('d1', rep.address)
        prefixes = [rep.features.copy()]
        for tool, params in [('node', dict(name='literal.Sun')),
                             ('set', dict(target='obj4', property='p.shape', value='literal.star')),
                             ('set', dict(target='obj4', property='p.colour', value='literal.red'))]:
            index = len(v.events)
            call(v, tool, **params)
            rep.add(v.events[index:])
            prefixes.append(rep.features.copy())
        close(v)
        memory, answers = demonstration(v.state, v.messages, v.events)
        self.assertEqual(memory.features, rep.features)
        self.assertEqual(len(answers), len(prefixes))
        self.assertIsNone(OPS[answers[-1][1]])
        for (step, op, *args), expected in zip(answers, prefixes):
            self.assertEqual(memory.features[:step+1], expected)
            for i, key in enumerate(SLOTS[op]):
                self.assertLess(args[i], S+step)
                if key == 'target':
                    self.assertEqual(memory.handles[args[i]-S], 'obj4')
        self.assertLess(answers[0][0], memory.address['obj4']-S)
        self.assertNotIn('tool.draw-render', memory.history)

    def test_scale_beyond_presets_and_check_geometry(self):
        from wirevm.tools.editor_scene import dimensions
        from wirevm.tools.editor_svg import check, render
        start,_ = Canvas().add('node','Spark',shape='star')
        for direction,n in [('shrink',4),('grow',8)]:
            scene = start
            for i in range(n):
                before = dimensions(scene.get('obj1'))[:2]
                scene,_ = scene.edit('scale',dict(target='obj1',direction=direction))
                after = dimensions(scene.get('obj1'))[:2]
                self.assertTrue(all((b<a if direction=='shrink' else b>a) for a,b in zip(before,after)))
                self.assertFalse(check(render(scene),scene))
        huge,_ = start.edit('dimensions',dict(target='obj1',width='5000',height='23'))
        self.assertFalse(check(render(huge),huge))
        small,_ = start.edit('dimensions',dict(target='obj1',width='8',height='8'))
        with self.assertRaisesRegex(Refused,'Spark.*would not fit'):
            render(small)
        crowded,_ = start.add('node','Peer')
        crowded,_ = crowded.edit('dimensions',dict(target='obj1',width='650',height='120'))
        self.assertRegex(check(render(crowded),crowded)[0],r'Peer and Spark would overlap')

    def test_layout_preserves_a_cycle_and_an_isolated_node(self):
        from wirevm.tools.editor_svg import check, render
        scene = self.start.scene
        scene,_ = scene.add('node','Spark',shape='star')
        for a,b in [(1,2),(2,1),(1,3)]:
            scene,_ = scene.add('edge','',start='obj'+str(a),end='obj'+str(b))
        scene,_ = scene.edit('set',dict(target='obj1',property='font',value='22'))
        self.assertEqual(scene.get('obj1').font,22)
        for preset in ('row','column','grid','tree','flow','ring','hub'):
            result,_ = scene.edit('layout',dict(members=[o.id for o in scene.nodes()],axis=preset))
            self.assertFalse(check(render(result),result),preset)
            self.assertEqual(result.objects[4:],scene.objects[4:])
            self.assertEqual(result.get('obj1').font,22)

    def test_editor_transactions(self):
        runs=[]
        def new(*args,**kw):
            vm = self.one(*args,**kw)
            runs.append(vm)
            return vm

        v = new()
        call(v,'node',name='literal.Sun')
        node = v.focus
        for k,value in [('shape','literal.star'),('colour','literal.red')]:
            call(v,'set',target=node,property='p.'+k,value=value)
        call(v,'arrow',**{'from':node,'to':'obj1'})
        edge = v.focus
        s = close(v)
        self.assertIn('data-shape="star"',v.svg)
        self.assertEqual(s.scene.get(edge).start,node)
        self.assertEqual(s.scene.get(node).colour,'red')
        self.assertEqual(len(s.back),1)
        v = new('Name the arrow Open.',s)
        call(v,'rename',target=edge,name='literal.Open')
        call(v,'redirect',edge=edge,to='obj2')
        call(v,'reverse',edge=edge)
        call(v,'reconnect',edge=edge,start='obj1')
        s = close(v)
        self.assertEqual((s.scene.get(edge).start,s.scene.get(edge).end),('obj1',node))
        v = new('Move Cloud above Sun.',s)
        call(v,'place',target='obj1',anchor=node,relation='p.above')
        s = close(v)
        self.assertLess(s.scene.get('obj1').y,s.scene.get(node).y)
        v = new(CREATE,s)
        call(v,'delete',target=node)
        s = close(v)
        self.assertEqual(len(s.scene.objects),3)
        for op,count in [('undo',5),('redo',3),('clear',0),('reset',3)]:
            v = new(CREATE,s)
            call(v,op,revision=v.revision)
            s = close(v)
            self.assertEqual(len(s.scene.objects),count)
        v = new()
        call(v,'shape',shape='literal.star')
        call(v,'scale',target=v.focus,direction='p.grow')
        call(v,'move',target=v.focus,position='p.down')
        call(v,'swap',target='obj2',other='obj1')
        call(v,'copy',target='obj2')
        call(v,'remove',target=v.focus)
        close(v)
        v = new(COORD)
        call(v,'at',target='obj1',x='literal.50',y='literal.60')
        call(v,'dimensions',target='obj1',width='literal.200',height='literal.120')
        self.assertEqual(close(v).scene.get('obj1').width,200)
        v = new()
        pair,=call(v,'pair',first='obj1',second='obj2')
        all_nodes,=call(v,'include',selection=pair,member='obj3')
        call(v,'layout',members=all_nodes,axis='p.column')
        call(v,'group',members=all_nodes,name='literal.Sun')
        call(v,'ungroup',target=v.focus)
        close(v)
        v = new(DATA)
        for k,n in [('North','12'),('South','23')]:
            call(v,'bar',label='literal.'+k,amount='literal.'+n)
        s=close(v)
        self.assertEqual(dict(s.scene.bars),{'North':12,'South':23})
        v = new(DATA,s)
        call(v,'clear-chart',revision='rev')
        self.assertFalse(close(v).scene.bars)
        v = new(ASK)
        call(v,'find',query='literal.blue')
        call(v,'ask-link',anchor='obj1',problem='issue.to')
        s=close(v)
        self.assertEqual(s.pending[:2],('to','obj1'))
        v = new('Hello!',s)
        call(v,'dialog-reply',source='user',choice='speech.greet')
        s=close(v)
        self.assertTrue(v.reply_syntax)
        self.assertTrue(s.pending)
        v = new('To Cloud.',s)
        call(v,'cancel',source='user')
        self.assertFalse(close(v).pending)
        v = new('My name is Pat.')
        slot,=call(v,'dialog-field',subject='party.user',field='field.name')
        call(v,'dialog-write',address=slot,value='literal.Pat')
        v = new('Which node?',close(v))
        slot,=call(v,'dialog-field',subject='party.user',field='field.name')
        answer,=call(v,'dialog-read',address=slot)
        call(v,'dialog-report',finding=answer)
        self.assertEqual(v.response,'Pat.')
        close(v)
        for op,params in [('ask',dict(problem='issue.target')),('select',dict(target='obj2')),
                          ('help',dict(source='user')),('examples',dict(source='user')),
                          ('explain',dict(revision='rev')),('count',dict(kind='p.node')),
                          ('inventory',dict(revision='rev')),('inspect',dict(target='obj1'))]:
            v = new('Show me the commands.')
            call(v,op,**params)
            self.assertTrue(v.response)
            self.assertEqual(close(v).scene,self.start.scene)
        v = new()
        image,=call(v,'export',revision='rev')
        call(v,'check',image=image)
        close(v)
        used={w.type for v in runs for w in v.trace}
        self.assertTrue(used <= ALLOWED)
        self.assertFalse({'tool.dialog-name','tool.dialog-recall','tool.dialog-resume'} & ALLOWED)
        lines = [PUBLIC]+[(*v.state,*v.messages,*v.events) for v in runs]
        data = ''.join(' '.join(map(str,row))+'\n' for row in lines)
        subprocess.run(['node','experiments/editor/validate.mjs'],input=data,text=True,check=True)

    def test_atomicity_and_types(self):
        v = self.one()
        call(v,'node',name='literal.Sun')
        for bad in ('@z tool.draw-arrow from=$obj4 to=$obj4','@z tool.draw-delete target=$literal.Sun',
                    '@z tool.draw-reset revision=$rev','@z tool.draw-node name="Sun"',
                    '@z tool.draw-node name=$literal.Sun name=$literal.red',
                    '@z tool.draw-node name=$notyet'):
            with self.assertRaises(Refused):
                v.step(parse(bad)[0])
        with self.assertRaises(Refused):
            v.step(v.call('tool.halt',answer=v.events[-1].id))
        with self.assertRaises(Refused):
            v.finish()
        self.assertEqual(len(self.start.scene.objects),3)
        branch = v.fork()
        call(branch,'delete',target='obj4')
        with self.assertRaises(Refused):
            call(branch,'inspect',target='obj4')
        self.assertTrue(v.scene.get('obj4'))

    def test_no_overlapping_commit(self):
        v=self.one(COORD)
        for k in ('obj1','obj2'):
            call(v,'at',target=k,x='literal.50',y='literal.60')
        with self.assertRaisesRegex(Refused,'overlap'):
            close(v)
        self.assertFalse(v.halted)


class ConnectorTest(unittest.TestCase):
    def test_bends_attachments_and_rollback(self):
        from wirevm.tools.editor_svg import render,check
        from wirevm.tools.editor_geometry import connector, clear, rect
        from wirevm.tools.editor import attributes
        scene=Canvas.initial([('Client','blue'),('API','green'),('Cache','grey')])
        scene,key=scene.edit('arrow',{'from':'obj1','to':'obj3'})
        edge=scene.get(key)
        path=connector(edge,scene)
        self.assertGreater(len(path),2)
        self.assertTrue(all(clear(p,q,[rect(scene.get('obj2'))]) for p,q in zip(path,path[1:])))
        def setprop(name,value):
            return scene.edit('set',dict(target=key,property=name,value=value))[0]
        for prop,val in [('route','160,-150 500,-160'),('tail','270'),('tip','90')]:
            scene=setprop(prop,val)
        self.assertIn('route',[k for k,t,v in attributes(scene.get(key),'rev')])
        path=connector(scene.get(key),scene)
        self.assertEqual(path[0],(0,-43))
        self.assertEqual(path[-1],(640,43))
        self.assertIn((160,-150),path)
        self.assertIn((500,-160),path)
        scene,_=scene.edit('at',dict(target='obj3',x='540',y='320'))
        self.assertEqual(connector(scene.get(key),scene)[-1],(540,363))
        scene,_=scene.edit('reverse',dict(edge=key))
        self.assertEqual(scene.get(key).route,'500,-160 160,-150')
        self.assertEqual(scene.get(key).tip,270)
        for value in ('320,0','x,10','1,2 3','100001,0'):
            with self.assertRaises(Refused):
                setprop('route',value)
        self.assertEqual(check(render(scene),scene),())

    def test_palette(self):
        from wirevm.tools.editor_scene import BOOK
        from wirevm.tools.editor_svg import render,check
        for shape in BOOK['primitives']:
            with self.subTest(shape=shape):
                scene=Canvas.initial([('X','blue'),('Y','grey')])
                if shape!='rounded':
                    scene,_=scene.edit('set',dict(target='obj1',property='shape',value=shape))
                scene,_=scene.edit('arrow',{'from':'obj1','to':'obj2'})
                self.assertEqual(check(render(scene),scene),())
