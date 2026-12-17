// Static contract checks only. These probes never become training or evaluation data.
// From the repository root: node tools/check-drawing-contract.mjs [sopworld root]   (default: SOPWORLD_ROOT, else sopworld/)
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {resolve, dirname} from 'node:path'
import {pathToFileURL, fileURLToPath} from 'node:url'

const root = process.argv[2] ?? process.env.SOPWORLD_ROOT ?? resolve(dirname(fileURLToPath(import.meta.url)), '../sopworld')
const {World} = await import(pathToFileURL(resolve(root, 'src/index.mjs')).href)
const contracts = ['schemas/wirevm.sop', 'schemas/tools/drawing.sop'].map(p => readFileSync(p, 'utf8'))
const visible = `
@v draw.revision number=1
@a draw.node id="n1" label="API"
@b draw.node id="n2" label="DB"
@g draw.group id="g" label="Backend"
@edge draw.edge id="e1" label="write"
@p draw.value text="colour" source=$g
@x draw.value text="blue" source=$g
@place draw.value text="right" source=$g
@s draw.selection member=$a member=$b source=$g
@q draw.issue source=$a field="to" candidate=$b
@r tool.draw-render revision=$v
@svg draw.svg by=$r digest="example" revision=$v
`
const probes = {
  redirect: 'edge=$edge to=$a', find: 'query=$x', node: 'name=$x', arrow: 'from=$a to=$b',
  rename: 'target=$a name=$x', set: 'target=$edge property=$p value=$x',
  move: 'target=$g position=$place', remove: 'target=$g', group: 'members=$s name=$x',
  ungroup: 'target=$g', ask: 'problem=$q', render: 'revision=$v', check: 'image=$svg'
}
let count = 0
function check(name, args, violation) {
  const world = new World()
  for (const source of contracts) world.load(source)
  const call = '@check tool.draw-' + name + ' ' + args
  const result = world.tell(visible + call)
  assert.equal(result.ok, !violation, call + ' ' + JSON.stringify(result.violations))
  if (violation) assert.ok(result.violations.some(v => v.id === 'check' && v.kind === violation), call)
  count++
}
for (const [name, args] of Object.entries(probes)) {
  check(name, args)
  const fields = args.split(' ')
  for (let i = 0; i < fields.length; i++) {
    check(name, fields.filter((_, j) => j !== i).join(' '), 'missing-key')
  }
}
check('arrow', 'from=$b to=$a')
check('arrow', 'from=$a to=$g', 'domain')
check('arrow', 'from=$a to="DB"', 'domain')
check('arrow', 'from=$a to=$b color="red"', 'unknown-key')
check('arrow', 'from=$a to=$b to=$a', 'cardinality')
check('ask', 'problem=$b', 'domain')
check('check', 'image=$v', 'domain')
console.log(Object.keys(probes).length, 'drawing call shapes,', count, 'structural checks passed')
