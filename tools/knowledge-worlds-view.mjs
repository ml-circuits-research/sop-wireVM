#!/usr/bin/env node
// The tools of sop-knowledge-worlds (tools/knowledge-worlds/, copied unchanged) expect the worlds at
// docs/worlds/<world>/{schema.sop, shards/..., ...}. In sop-wireVM a world's schema is in schemas/worlds/<world>/
// and everything else of it in worlds/<world>/. This script materialises the expected view
//
//   tools/knowledge-worlds/docs/worlds/      git-ignored (by tools/knowledge-worlds/docs/.gitignore), updated on every run
//
// from the two trees, with hard links (a copy where a link cannot be made), so the original tools and their
// defaults run unchanged. Every run brings the view up to date file by file (a stale entry is replaced by an atomic
// rename, a file no longer in the trees is removed), so it is cheap and safe to run before each use, also from
// several processes at once (soplang-nlu does so when given a sop-wireVM checkout). The global files of docs/worlds (index.json, vocab*.json, LICENSES.md, ...) are placed
// as schemas/worlds/MANIFEST.tsv records them; every k.* and w.* world of both trees is included.
//
//   node tools/knowledge-worlds-view.mjs                          build the view, compare it with the manifest
//   node tools/knowledge-worlds-view.mjs -- node tools/validate.mjs   build it, then run a command in tools/knowledge-worlds/
//   node tools/knowledge-worlds-view.mjs -- node tools/build-catalog.mjs --check
//
// A hard link shares the file: a tool that rewrites a file in place (writeFileSync) changes the file in worlds/ or
// schemas/worlds/ too. A file a tool creates anew, or replaces by renaming, exists only in the view: copy it back by
// hand (such files are removed from the view on the next run).
import {existsSync, readFileSync, readdirSync, statSync, mkdirSync, rmSync, linkSync, copyFileSync, renameSync, rmdirSync, utimesSync} from 'node:fs'
import {join, dirname, resolve, relative} from 'node:path'
import {fileURLToPath} from 'node:url'
import {spawnSync} from 'node:child_process'

const REPO = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const KW = join(REPO, 'tools', 'knowledge-worlds')
const VIEW = join(KW, 'docs', 'worlds')
const SCHEMAS = join(REPO, 'schemas', 'worlds')
const WORLDS = join(REPO, 'worlds')
const MANIFEST = join(SCHEMAS, 'MANIFEST.tsv')
const isWorld = (name) => /^[kw]\./.test(name)

let linked = 0, copied = 0, kept = 0
function place(from, to) {
  const a = statSync(from)
  let b = null
  try { b = statSync(to) } catch {}
  // up to date: the same file (a hard link), or, where links cannot be made, a copy of the same size and time
  if (b && ((a.ino === b.ino && a.dev === b.dev) || (copied && b.size === a.size && b.mtimeMs === a.mtimeMs))) { kept++; return }
  mkdirSync(dirname(to), {recursive: true})
  const temp = `${to}.view-${process.pid}`
  rmSync(temp, {force: true})
  try { linkSync(from, temp); linked++ } catch { copyFileSync(from, temp); utimesSync(temp, a.atime, a.mtime); copied++ }
  renameSync(temp, to)                                              // atomic: a reader sees the old or the new file
}
function* files(dir) {
  for (const name of readdirSync(dir).sort()) {
    const path = join(dir, name)
    if (statSync(path).isDirectory()) yield* files(path)
    else yield path
  }
}

export function buildView() {
  mkdirSync(VIEW, {recursive: true})
  const rows = readFileSync(MANIFEST, 'utf8').trim().split('\n').slice(1).map((l) => l.split('\t'))
  const placed = new Set()
  for (const [source, destination] of rows) {                       // the global files of docs/worlds
    if (source.includes('/')) continue
    if (existsSync(join(REPO, destination))) { place(join(REPO, destination), join(VIEW, source)); placed.add(source) }
  }
  const worlds = new Set([...readdirSync(SCHEMAS), ...readdirSync(WORLDS)].filter(isWorld))
  for (const world of [...worlds].sort()) {
    const schema = join(SCHEMAS, world, 'schema.sop')
    if (existsSync(schema)) { place(schema, join(VIEW, world, 'schema.sop')); placed.add(`${world}/schema.sop`) }
    if (existsSync(join(WORLDS, world)) && statSync(join(WORLDS, world)).isDirectory()) {
      for (const file of files(join(WORLDS, world))) {
        const rel = relative(WORLDS, file).split('\\').join('/')
        place(file, join(VIEW, rel)); placed.add(rel)
      }
    }
  }
  const prune = (dir) => {                                          // what is no longer in the trees leaves the view
    for (const name of readdirSync(dir)) {
      const path = join(dir, name)
      if (statSync(path).isDirectory()) { prune(path); try { rmdirSync(path) } catch {} }
      else if (!placed.has(relative(VIEW, path).split('\\').join('/')) && !/\.view-\d+$/.test(name)) rmSync(path, {force: true})
    }
  }
  prune(VIEW)
  const expected = new Set(rows.map(([source]) => source))
  const missing = [...expected].filter((s) => !placed.has(s))
  const added = [...placed].filter((s) => !expected.has(s))
  return {files: placed.size, linked, copied, kept, missing, added}
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const r = buildView()
  console.error(`knowledge-worlds view: ${relative(REPO, VIEW)}: ${r.files} files (${r.kept} up to date, ${r.linked} linked, ${r.copied} copied); ` +
    `not in schemas/worlds/MANIFEST.tsv: ${r.added.length}; in it but missing: ${r.missing.length}`)
  for (const s of r.missing) console.error(`  missing: ${s}`)
  for (const s of r.added) console.error(`  added since the import: ${s}`)
  const cut = process.argv.indexOf('--')
  if (cut > 0 && process.argv.length > cut + 1) {
    const [command, ...args] = process.argv.slice(cut + 1)
    const run = spawnSync(command, args, {cwd: KW, stdio: 'inherit'})
    process.exit(run.status ?? 1)
  }
  process.exit(r.missing.length ? 1 : 0)
}
