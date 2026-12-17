#!/usr/bin/env node
// Two checks against sopworld, the SOP Lang engine (in-repository sopworld/, formerly soplang-words-lib):
//   1. schemas/wirevm.sop loads as a matrix, and a run of the machine (a circuit) is accepted as facts under it;
//   2. TWires can be hosted as sopworld actions (core.action with a host function): the same two steps give 72.
//   node tools/check-with-sopworld.mjs [sopworld root] [run.sop]     (default root: SOPWORLD_ROOT, else sopworld/)
import {readFileSync, statSync} from 'node:fs'
import {pathToFileURL, fileURLToPath} from 'node:url'
import {resolve, dirname} from 'node:path'

const here = dirname(fileURLToPath(import.meta.url))
const argv = process.argv.slice(2)
const isDir = p => { try { return statSync(p).isDirectory() } catch { return false } }
const root = isDir(argv[0]) ? argv.shift() : process.env.SOPWORLD_ROOT || resolve(here, '../sopworld')
const [runFile] = argv
const {World} = await import(pathToFileURL(resolve(root, 'src/index.mjs')).href)
const schema = readFileSync(resolve(here, '../schemas/wirevm.sop'), 'utf8')
const run = runFile ? readFileSync(runFile, 'utf8') : `
@w1 syntax.clause form=declarative verb="sold" subject=$w2 complement=$w3
@w2 syntax.nominal head="Natalia"
@w3 syntax.nominal dependent="48" head="clips"
@w4 syntax.nominal dependent="half" dependent="as" dependent="many" head="clips"
@q1 vm.num value=48 of=$w3 unit="clips"
@k.half k.number word="half" value=0.5
@r1 vm.num value=24 by=$t2
@r2 vm.num value=72 by=$t3
@t1 tool.kb-find about=$w4
@t2 tool.mul a=$q1 b=$k.half
@t3 tool.add a=$q1 b=$r1
@t4 tool.halt answer=$r2`
let failed = false

// 1. the schema and a run
const w = new World()
w.load(schema)
const told = w.tell(run)
console.log(`run: ${told.ok ? 'accepted' : 'refused'}, ${told.added.length} wires`, told.ok ? '' : JSON.stringify(told.violations))
failed ||= !told.ok
const bad = w.tell('@t9 tool.add a=$q1')                       // b is required: an open key, not a refusal
const dangling = w.tell('@t10 tool.add a=$q1 b=$nowhere')      // a reference to no wire
console.log('a call that refers to no wire:', dangling.ok ? 'accepted (unexpected)' : 'refused: ' + dangling.violations[0].kind)
failed ||= dangling.ok
const unknown = w.tell('@t11 tool.add a=$q1 b=$r1 c=$r2')      // a key the contract does not have
console.log('a call with an undeclared parameter:', unknown.ok ? 'accepted (unexpected)' : 'refused: ' + unknown.violations[0].kind)
failed ||= unknown.ok
void bad

// 2. TWires as actions of a world
let n = 0
const arith = op => (ctx, args) => {
  const [a, b] = [args.a, args.b].map(id => Number(ctx.val(ctx.get(id), 'value')))
  const v = op === 'add' ? a + b : op === 'sub' ? a - b : op === 'mul' ? a * b : a / b
  const id = 'r' + (++n)
  ctx.tell(`@${id} vm.num value=${v}`)
  return id
}
const host = new World({actions: {add: arith('add'), sub: arith('sub'), mul: arith('mul'), div: arith('div')}})
host.load(schema + ['add', 'sub', 'mul', 'div'].map(op => `\n@act.${op} core.action name=${op} fn=${op} required=a required=b`).join(''))
host.tell('@q1 vm.num value=48\n@k.half k.number word="half" value=0.5')
const first = host.act({action: 'mul', args: {a: 'q1', b: 'k.half'}})
const second = host.act({action: 'add', args: {a: 'q1', b: first.value}})
const answer = host.get(second.value).attrs.value[0]
console.log('TWires as sopworld actions: 48 * 0.5, then + 48 =', answer, '| a missing argument:', JSON.stringify(host.act({action: 'add', args: {a: 'q1'}}).missing))
failed ||= answer !== '72'
process.exit(failed ? 1 : 0)
