// WireVM supplies the knowledge library locally. Optional pilot fixtures require an
// explicit local checkout. Importing this module never invokes git or the network.
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { buildView } from '../../tools/knowledge-worlds-view.mjs';

const local = fileURLToPath(new URL('../../tools/knowledge-worlds/', import.meta.url));
export const REPOS = [{ name: 'wirevm', kind: 'knowledge' }, { name: 'psys2', kind: 'application' }];
let ready = false;
export function checkout(name) {
  if (name === 'wirevm') {
    if (!ready) {
      if (buildView().missing.length) throw new Error('Missing WireVM knowledge files');
      ready = true;
    }
    return local;
  }
  const pilot = process.env.PSYS2_DIR;
  return name === 'psys2' && pilot && existsSync(pilot) ? resolve(pilot) + '/' : null;
}
/** The knowledge repositories, in order of precedence: [{ name, dir }] (dir null offline). */
export const knowledgeDirs = () => REPOS.filter((r) => r.kind === 'knowledge').map((r) => ({ name: r.name, dir: checkout(r.name) }));
/** The first knowledge repository (the one the published w.* and k.* worlds come from today). */
export const worldsDir = () => knowledgeDirs()[0]?.dir ?? null;
export const psys2Dir = () => checkout('psys2');

/** The SOP text of a published world: its schema and its shards, in order. */
export function worldText(name) {
  const dir = worldsDir();
  if (!dir) return null;
  const base = `${dir}docs/worlds/${name}/`;
  if (!existsSync(base)) throw new Error(`no published world ${name} in ${REPOS.find((r) => r.kind === 'knowledge').name}`);
  const parts = [readFileSync(base + 'schema.sop', 'utf8')];
  if (existsSync(base + 'shards')) for (const f of readdirSync(base + 'shards').filter((x) => x.endsWith('.sop')).sort()) parts.push(readFileSync(base + 'shards/' + f, 'utf8'));
  return parts.join('\n');
}

/** Every published world of the first knowledge repository, as [{ id, schemaText, shards: [{ id, text }] }] (for factStore). */
export function publishedWorlds() {
  const dir = worldsDir();
  if (!dir) return null;
  const root = `${dir}docs/worlds/`;
  return readdirSync(root).filter((d) => /^[kw]\./.test(d) && existsSync(`${root}${d}/schema.sop`)).sort().map((id) => ({
    id, schemaText: readFileSync(`${root}${id}/schema.sop`, 'utf8'),
    shards: existsSync(`${root}${id}/shards`) ? readdirSync(`${root}${id}/shards`).filter((f) => f.endsWith('.sop')).sort().map((f) => ({ id: `${id}/shards/${f.slice(0, -4)}`, text: readFileSync(`${root}${id}/shards/${f}`, 'utf8') })) : [],
  }));
}

/**
 * A World with every schema of the first knowledge repository and, of the worlds named, only the
 * facts of the types named (a 46 MB world is read for its object names alone). `facts`:
 * { world: [types] }. Returns the World, or null offline.
 */
export async function catalogWorld(facts) {
  const dir = worldsDir();
  if (!dir) return null;
  const { World } = await import('../src/index.mjs');
  const D = `${dir}docs/worlds/`, w = new World();
  const schemas = readdirSync(D).filter((d) => /^[kw]\./.test(d) && existsSync(`${D}${d}/schema.sop`)).map((d) => readFileSync(`${D}${d}/schema.sop`, 'utf8')).join('\n');
  if (!w.tell(schemas).ok) throw new Error('the schemas of the knowledge repository do not load together');
  for (const [name, types] of Object.entries(facts)) {
    const lines = [];
    const walk = (d) => { for (const f of readdirSync(d, { withFileTypes: true })) { if (f.isDirectory()) walk(`${d}${f.name}/`); else if (f.name.endsWith('.sop') && f.name !== 'schema.sop') for (const l of readFileSync(d + f.name, 'utf8').split('\n')) if (types.some((t) => l.includes(` ${t} `))) lines.push(l); } };
    walk(`${D}${name}/`);
    const r = w.tell(lines.join('\n'));
    if (!r.ok) throw new Error(`${name}: ${JSON.stringify(r.violations?.slice(0, 1))}`);
  }
  return w;
}
