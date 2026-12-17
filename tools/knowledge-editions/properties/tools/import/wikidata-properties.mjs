// Every Wikidata property (goal-to-tool handoff item 1, 2026-12-11): the Wikidata Query Service export
// `vocabulary.json` of external-data/wikidata-schema/2026-12-11 (the query `vocabulary.rq` beside it, written in the
// retired goal-to-tool project at 9ea294d) -> k.kinds.wikidata_property, one wire per property, in shards
// `k.kinds/shards/wikidata-properties-NN.sop`. Deterministic: the same export gives the same shards.
//   node tools/import/wikidata-properties.mjs [--from <folder with vocabulary.json>]
// The export is not in the repository (docs/worlds/LARGE-SOURCES.md, `wikidata-schema/`); without it the tool says so
// and writes nothing.
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { parse } from '../sopworld/sopworld.mjs';
import { WORLDS_DIR, scanWorlds } from '../lib/worlds.mjs';
import { wire, header, writeShards, splitParts } from './lib.mjs';

export const VERSION = '2026-12-11';
export const SOURCE = `wikidata-schema ${VERSION}`;
export const GOAL_TO_TOOL = 'goal-to-tool 9ea294d';
export const DIGEST = '64f3fb5369722a2865c83ab0225716f4eac17e45dc6a5dc06f95573137cd644a';
export const DEFAULT_FROM = process.env.WIKIDATA_SCHEMA_DIR;
export const PREFIX = 'wikidata-properties';
const ENTITY = 'http://www.wikidata.org/entity/';
const PRED = {
  'http://www.w3.org/2000/01/rdf-schema#label': 'name', 'http://schema.org/description': 'about',
  'http://www.w3.org/2004/02/skos/core#altLabel': 'alias', 'http://wikiba.se/ontology#propertyType': 'datatype',
  'http://www.wikidata.org/prop/direct/P31': 'class', 'http://www.wikidata.org/prop/direct/P1647': 'subproperty_of',
  'http://www.wikidata.org/prop/direct/P1696': 'inverse', 'http://www.wikidata.org/prop/direct/P1659': 'related',
  'http://www.wikidata.org/prop/direct/P1628': 'equivalent',
};
const ORDER = ['name', 'alias', 'about', 'datatype', 'class', 'subproperty_of', 'inverse', 'related', 'equivalent'];
const STRING = new Set(['name', 'alias', 'about', 'equivalent']);
const tok = (t) => (t?.startsWith('"') ? JSON.parse(t) : t);
const num = (code) => Number(code.slice(1));
const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
// A code or a value of a Wikidata IRI: P36, Q18608871, WikibaseItem.
const short = (iri) => (iri.startsWith(ENTITY) ? iri.slice(ENTITY.length) : iri.startsWith('http://wikiba.se/ontology#') ? iri.split('#')[1] : iri);

// The keys of our worlds (k.kinds.relation), without those of this type: a property named like one is joined to it.
function ourKeys() {
  const keys = new Set();
  for (const world of scanWorlds()) if (world.id === 'k.kinds') for (const shard of world.shards) {
    if (!shard.id.split('/').pop().startsWith('relations-')) continue;
    for (const w of parse(shard.text)) if (w.type === 'k.kinds.relation' && tok(w.attrs.type?.[0]) !== 'k.kinds.wikidata_property') for (const k of w.attrs.key ?? []) keys.add(tok(k));
  }
  return keys;
}

export function wikidataProperties(text, keys = ourKeys()) {
  const rows = JSON.parse(text).results.bindings;
  const props = new Map();
  for (const r of rows) {
    const code = short(r.property.value), key = PRED[r.predicate.value];
    if (!key) continue;
    const p = props.get(code) ?? Object.fromEntries(ORDER.map((k) => [k, new Set()]));
    p[key].add(r.object.type === 'uri' ? short(r.object.value) : r.object.value);
    props.set(code, p);
  }
  const asKey = (name) => name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');
  const groups = [];
  let joined = 0;
  for (const code of [...props.keys()].sort((a, b) => num(a) - num(b))) {
    const p = props.get(code);
    const entries = [['code', code]];
    for (const k of ORDER) for (const v of [...p[k]].sort(k === 'class' || k === 'subproperty_of' || k === 'inverse' || k === 'related' ? (a, b) => num(a) - num(b) || cmp(a, b) : cmp)) {
      if (k === 'name' && p.name.size > 1) continue; // one English label per property; none has two
      entries.push([k, STRING.has(k) ? { string: v } : v]);
    }
    const name = [...p.name][0];
    if (name && keys.has(asKey(name))) { entries.push(['key', asKey(name)]); joined++; }
    groups.push({ code, lines: [`${wire(`k.kinds.wikidata_property.${code}`, 'k.kinds.wikidata_property', entries, SOURCE)} core.source=${JSON.stringify(GOAL_TO_TOOL)}`] });
  }
  const parts = splitParts(groups, { maxWires: 1000, maxBytes: 250000 });
  const files = {};
  parts.forEach((part, i) => {
    const name = `${PREFIX}-${String(i + 1).padStart(2, '0')}`;
    files[`${name}.sop`] = `${header({ id: `k.kinds/shards/${name}`, about: `Wikidata properties ${part[0].code} to ${part.at(-1).code} (${part.length}): English name, other names, description, datatype, classes, super-, inverse and related properties, equivalents in other vocabularies, and the key of these worlds with the same name`,
      sources: [`${SOURCE} (Wikidata Query Service export vocabulary.json, sha256 ${DIGEST}, CC0-1.0)`, `${GOAL_TO_TOOL} (the query, written in the retired goal-to-tool project, MIT)`], license: 'CC0-1.0', script: 'tools/import/wikidata-properties.mjs' })}\n${part.flatMap((g) => g.lines).join('\n')}\n`;
  });
  return { files, stats: { properties: groups.length, shards: parts.length, joined } };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const i = process.argv.indexOf('--from');
  const from = i < 0 ? DEFAULT_FROM : process.argv[i + 1];
  if (!from) throw Error('Use --from with the folder containing vocabulary.json');
  const path = join(from, 'vocabulary.json');
  if (!existsSync(path)) { console.error(`no export at ${path} (docs/worlds/LARGE-SOURCES.md): nothing written`); process.exit(1); }
  const text = readFileSync(path);
  const digest = createHash('sha256').update(text).digest('hex');
  if (digest !== DIGEST) { console.error(`vocabulary.json has sha256 ${digest}, not ${DIGEST}: nothing written`); process.exit(1); }
  const { files, stats } = wikidataProperties(text.toString('utf8'));
  writeShards(join(WORLDS_DIR, 'k.kinds', 'shards'), files, PREFIX);
  console.log(JSON.stringify(stats));
}
