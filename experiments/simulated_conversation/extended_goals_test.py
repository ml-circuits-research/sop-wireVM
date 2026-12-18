"""Offline constraints and executable witnesses. No test messages enter the sampler."""
from collections import Counter
import json
import os
import subprocess
import unittest

if __package__:
    from .extended_goals import generate, FAMILIES, inventory
    from .transfer_goals import configuration, digest, generate as transfer, inventory as transfer_inventory, KEYS
else:
    from extended_goals import generate, FAMILIES, inventory
    from transfer_goals import configuration, digest, generate as transfer, inventory as transfer_inventory, KEYS


def demands(g):
    """Potential one-detail requests. Actual speakers can combine or retry them."""
    b = g.get('board', {})
    return (sum(len(e['initial']) + len(e['correction']) + len(e['recall']) for e in g['entities'])
            + len(g['questions']) + sum(map(len, g['nodes'])) + len(g['arrows'])
            + ('original' in b) + 2 * ('temporary' in b) + ('finalSelection' in b)
            + ('below' in b) + ('layout' in b))


class ExtendedGoals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = inventory()
        cls.goals = list(generate('extended-offline', 1200))

    def test_stability_and_split(self):
        self.assertEqual(self.goals[:13], list(generate('extended-offline', 13)))
        self.assertNotEqual(self.goals[:3], list(generate('another-seed', 3)))
        self.assertEqual(Counter(g['family'] for g in self.goals), {f:400 for f in FAMILIES})
        signatures = {digest({k:v for k,v in g.items() if k not in ('style', 'family')}) for g in self.goals}
        self.assertEqual(len(signatures), len(self.goals))
        reserved, _, _ = transfer_inventory()
        names = {v.casefold() for k in KEYS for v in reserved[k]}
        other = {digest(configuration(g)) for g in transfer('independent-offline', 180)}
        roles = set()
        for g in self.goals:
            self.assertNotIn(digest(configuration(g)), other)
            self.assertFalse(set(g) - {'family','nodes','arrows','board','entities','questions','style'})
            self.assertIn(g['style'], self.source['styles'])
            self.assertIn(demands(g), range(12, 17))
            self.assertNotRegex(json.dumps(g), r'(?i)\b(?:hobby|group)\b|tool\.|literal\.|syntax\.|@t[0-9]')
            words = [n['label'] for n in g['nodes']] + list(g.get('board', {}).values())
            for e in g['entities']:
                if e['role']:
                    roles.add(e['role'])
                    words.append(e['role'])
                words.extend(e['initial'].values())
                words.extend(e['correction'].values())
            for q in g['questions']:
                self.assertIn(q, self.source['capitals'])
                words.extend([q['term'], q['value']])
            self.assertEqual({w.casefold() for w in words} & names, set())
        self.assertTrue(roles & set(self.source['nouns']['jobs']))

    def test_revisits_and_feasible_updates(self):
        values = self.source['values']
        for g in self.goals:
            entities = g['entities']
            self.assertEqual(bool(entities), g['family'] != 'extended-diagram')
            self.assertEqual(bool(g['nodes']), g['family'] != 'extended-dialogue')
            if not entities:
                continue
            self.assertEqual(len({e['role'] for e in entities}), len(entities))
            self.assertTrue(any(e['correction'] for e in entities))
            names = [e['initial']['name'] for e in entities if 'name' in e['initial']]
            self.assertEqual(len(names), len(set(names)))
            for e in entities:
                self.assertEqual(set(e), {'role','category','initial','correction','recall'})
                self.assertCountEqual(e['initial'].keys(), e['recall'])
                for k,v in e['initial'].items():
                    self.assertIn(v, names if k == 'companion' else values[k])
                for k,v in e['correction'].items():
                    self.assertIn(v, values[k])
                    self.assertNotEqual(e['initial'][k], v)
            if g['family']=='extended-dialogue':
                self.assertGreaterEqual(sum(e['category']=='person' for e in entities), 2)

    def test_board(self):
        for g in self.goals:
            if not g['nodes']:
                self.assertFalse(g['arrows'] or 'board' in g)
                continue
            b = g['board']
            labels = [n['label'] for n in g['nodes']]
            self.assertLessEqual(set(b), {'original','renameTo','temporary','finalSelection','anchor','below','layout'})
            self.assertNotEqual('layout' in b, 'below' in b)
            self.assertNotEqual('temporary' in b, 'original' in b)
            self.assertEqual('original' in b, 'renameTo' in b)
            self.assertEqual('anchor' in b, 'below' in b)
            self.assertNotIn(b.get('original', b.get('temporary')), labels)
            self.assertIn(b.get('original', b.get('temporary')), self.source['labels'])
            self.assertEqual(len(set(labels)), len(labels))
            for k in ('renameTo','anchor','below','finalSelection'):
                if k in b:
                    self.assertIn(b[k], labels)
            if 'below' in b:
                self.assertNotEqual(b['anchor'], b['below'])
            self.assertEqual(len(g['arrows']), len(labels)-1)
            self.assertEqual([end for _,end in g['arrows']], labels[1:])
            for a,z in g['arrows']:
                self.assertLess(labels.index(a), labels.index(z))
            for n in g['nodes']:
                self.assertLessEqual(set(n), {'label','colour','shape'})
                self.assertIn(n['label'], self.source['labels'])
                if 'colour' in n:
                    self.assertIn(n['colour'], self.source['colours'])
                    self.assertNotEqual(n['colour'], 'grey')
                if 'shape' in n:
                    self.assertIn(n['shape'], self.source['shapes'])
                    self.assertNotEqual(n['shape'], 'rounded')

    def test_real_reader_and_executor(self):
        # All 1,200 pass through the current outcome interface. Eight witnesses
        # additionally use the real reader, checked arguments, commits and Save/Open.
        subprocess.run(['node', '--input-type=module', '-e', WITNESSES], check=True,
                       input=json.dumps(self.goals), text=True,
                       env=dict(os.environ, CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='1',
                                OPENBLAS_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1'))


WITNESSES = r"""
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {resources,initialWorld,restored} from './experiments/simulated_conversation/world.mjs'
import {forHuman,outstanding} from './experiments/simulated_conversation/outcome.mjs'
import {dump} from './browser/editor-state.mjs'
import {wireTarget} from './browser/policy-contract.mjs'
import {request} from './experiments/compare/inference.mjs'
import {sentences} from './experiments/schema_tools/load.mjs'
const goals=JSON.parse(readFileSync(0,'utf8'))
const ctx=await resources(), rt=ctx.runtime, start=initialWorld(rt)
const action=(op,args)=>({type:'tool.'+op,args}), literal=s=>'literal.'+s
// English fixtures only. Never pass field IDs or the private goal to the reader.
function fixture(e,k,v){
  const who='my '+e.role
  const pair={
    name:[who+' is called '+v,'What is '+who+' called'],
    likes:[who+' likes '+v,'What does '+who+' like'],
    feeling:[who+' feels '+v,'How is '+who+' feeling'],
    city:[who+' lives in '+v,'Where does '+who+' live'],
    colour:[who+' is '+v,'What colour is '+who],
    place:[who+' is in '+v,'Where is '+who],
    work:['I work as a '+v,'What do I do for work'],
    activity:['I am '+v,'What am I doing'],
    time:[who+' is on '+v,'When is '+who],
    companion:[who+' is with '+v,'Who is coming with me to '+who]
  }[k]
  return v?pair[0]+'.':pair[1]+'?'
}
try {
  const blank=restored(rt,start)
  for(const g of goals) {
    assert(outstanding(g,blank,[]).length)
    for(const q of forHuman(g).questions)assert.deepEqual(Object.keys(q).sort(),['field','term'])
  }
  const examples=goals.slice(0,6)
  for(const kind of ['animal','event'])
    examples.push(goals.find(g=>g.family==='extended-dialogue'&&g.entities.some(e=>e.category===kind)))
  for(const g of examples) {
    let state=restored(rt,start)
    const records=[]
    async function turn(text,...actions){
      const {syntax}=await ctx.read(text)
      assert(syntax,text)
      const tx=request(rt,state,sentences(syntax),text)
      for(const item of actions){
        const call=typeof item==='function'?item(tx):item
        wireTarget(rt.lib.config,tx.enc,call)
        await tx.step(call)
      }
      const result=tx.finish()
      records.push({clock:state.index,observations:tx.observations,response:result.response})
      state=restored(rt,dump(rt.host,result.session))
    }
    const b=g.board??{}, id=x=>state.scene.objects.find(n=>n.label===x).id
    const node=x=>turn('Add a node named '+x+'.',action('draw-node',{name:literal(x)}))
    const link=e=>e.role?[action('frame-link',{parent:'party.user',relation:'relation.role',
      role:literal(e.role),kind:'kind.'+e.category})]:[]
    const subject=e=>e.role?'d1':'party.user'
    if(b.temporary)await node(b.temporary)
    for(const n of g.nodes)await node(n.label===b.renameTo?b.original:n.label)
    for(const change of ['initial','correction'])for(const e of g.entities)
      for(const [field,value] of Object.entries(e[change])){
        const text=(change==='initial'?'':'Actually, ')+fixture(e,field,value)
        await turn(text,...link(e),action('frame-set',{subject:subject(e),field:'field.'+field,
          value:literal(value),act:change==='initial'?'act.write':'act.correct'}))
      }
    if(b.original)await turn('Rename '+b.original+' to '+b.renameTo+'.',
        action('draw-rename',{target:id(b.original),name:literal(b.renameTo)}))
    if(b.temporary)await turn('Remove '+b.temporary+'.',action('draw-remove',{target:id(b.temporary)}))
    for(const [a,z] of g.arrows)await turn('Connect '+a+' to '+z+'.',action('draw-arrow',{from:id(a),to:id(z)}))
    for(const n of g.nodes)for(const k of ['colour','shape'])if(n[k])
      await turn('Make '+n.label+' '+n[k]+'.',action('draw-set',{target:id(n.label),property:'p.'+k,value:literal(n[k])}))
    if(b.layout)await turn('Use '+b.layout+' layout.',action('draw-all',{revision:'rev'}),
        action('draw-layout',{members:'d1',axis:'p.'+b.layout}))
    if(b.below)await turn('Put '+b.below+' below '+b.anchor+'.',
        action('draw-place',{target:id(b.below),relation:literal('below'),anchor:id(b.anchor)}))
    if(b.finalSelection)await turn('Select '+b.finalSelection+'.',action('draw-select',{target:id(b.finalSelection)}))
    for(const q of g.questions)await turn('What is the capital of '+q.term+'?',
        action('knowledge-find',{query:literal(q.term),source:'knowledge.'+q.source}),
        action('knowledge-get',{batch:'batch.t1',field:'kb.'+q.field,direction:'direction.out'}))
    for(const e of g.entities)for(const field of e.recall)
      await turn(fixture(e,field),...link(e),
        action('frame-lookup',{subject:subject(e),field:'field.'+field}),
        tx=>action('dialog-report',{finding:tx.observations.findLast(w=>w.type==='dialog.finding').id}))
    assert.deepEqual(outstanding(g,state,records),[])
    if(g.entities.length)assert(outstanding(g,state,records.slice(0,-1)).includes('recall'))
    if(g.board)assert(outstanding(g,{...state,back:[]},records).includes('diagram'))
  }
} finally {
  await ctx.close()
}
"""

if __name__ == '__main__':
    unittest.main()
