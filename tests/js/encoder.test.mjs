import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {encodeCircuit,constantFeatures,hasher,bundle} from '../../browser/editor-encoder.mjs'
import {wire,str,ref,atom} from '../../browser/editor-wires.mjs'
import {compileState,SOPWorldInstance} from '../../browser/sop-world-instance.mjs'
const config={bins:16384,public:[],classes:[]}
const pair=hasher(config.bins)
const encode=(state,input=[])=>encodeCircuit(config,state,input)
const features=rows=>encode(rows).features
const value='Zα-83731火'

test('an unseen SOP world needs no model rules or field map',()=>{
  const schema=compileState([[
    '@a core.type of=optics.lens closed=true',
    '@b core.slot of=optics.lens key=serial kind=string required=true',
    '@c core.type of=optics.array closed=true',
    '@d core.slot of=optics.array key=mount kind=ref to=optics.lens many=true'
  ].join('\n')],{parts:['optics.lens','optics.array']})
  const state=new SOPWorldInstance(schema,[wire('mount','optics.array',ref('mount','lens')),
    wire('lens','optics.lens',str('serial',value))])
  const request=wire('q','other.signal',str('token',value))
  const rep=encode([...state],[request])
  const [links,part,reading]=rep.features
  const has=(f,p)=>f.some(r=>r.every((x,j)=>x===p[j]))
  assert.ok(has(links,pair('address','1'))&&has(part,pair('address','1')))
  const shared=pair('value',value)
  assert.ok(has(part,shared)&&has(reading,shared))
  assert.ok(has(constantFeatures({...config,public:[request]})[0],shared))
  assert.notDeepEqual(part,reading)
  assert.deepEqual(encode([], [request]).features[0].slice(3),reading.slice(3))
  assert.deepEqual(encode([wire('x','other.signal',str('token','absent'))],[request]).features[1].slice(3),reading.slice(3))
})

test('repeated keys keep order, arbitrary IDs do not supply hints, no future links',()=>{
  const set=(id,b,c)=>[wire(id,'z',ref('r',b),ref('r',c)),wire('x','v'),wire('y','v')]
  assert.deepEqual(features(set('a','x','y')),features(set('b','x','y')))
  assert.notDeepEqual(features(set('a','x','y')),features(set('a','y','x')))
  const keys=(a,b)=>features([wire('n','z',str('p',a),str('p',b))])
  assert.notDeepEqual(keys('b','a'),keys('a','b'))
  assert.notDeepEqual(keys('a','b'),features([wire('n','z',str('p','a'),atom('p','b'))]))
  assert.throws(()=>features([wire('n','z',ref('r','later'))]),/Missing reference/)
  const rep=encode([])
  const earlier=structuredClone(rep.features)
  rep.add(set('a','x','y'))
  assert.deepEqual(rep.features.slice(0,earlier.length),earlier)
  assert.throws(()=>rep.add([wire('a','v')]),/Duplicate/)
})

test('structural encoder has no imports or domain vocabulary and the VSA is independent of learned buckets',()=>{
  const body=readFileSync(new URL('../../browser/editor-encoder.mjs',import.meta.url),'utf8')
  assert.doesNotMatch(body,/\bimport\b|\b(?:draw|state|dialog|tool|syntax|vm)\.[a-z]+|\b(?:palette|ink|book|verb|nominal|colour|shape|head|dependent|marker|label)\b/)
  const small=hasher(2)
  assert.equal(small('value','a')[2],small('value','b')[2])
  assert.notDeepEqual(bundle([small('value','a')],1024),bundle([small('value','b')],1024))
  assert.deepEqual(bundle([small('value','a')],1024),bundle([pair('value','a')],1024))
})
