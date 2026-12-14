"""Compare first readings to accepted syntax cores on evaluation-only texts. No judge or training."""
import csv
import json
import os
import random
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from wirevm import reading

ROOT = Path(os.environ.get('SOP_DATASET', '../webmeet-dataset')) / 'syntax/eval/nlu'
readers = ['spacy-direct', 'rvss', 'brainvss']
rng = random.Random(1)
cases = []
for domain in sorted(ROOT.iterdir()):
    if not domain.is_dir() or domain.name == 'long-texts':
        continue
    rows = []
    for file in sorted(domain.glob('*.csv')):
        with file.open(newline='') as f:
            for row in csv.DictReader(f):
                if row.get('sop'):
                    rows.append([domain.name, row['text'], [row[k] for k in ('sop','sop2','sop3') if row.get(k)]])
    cases.extend(rng.sample(rows, 32))
with tempfile.TemporaryDirectory() as tmp:
    reading.KEPT = reading.LOCAL = tmp
    for name in readers:
        circuits = reading.Readings(name).read([case[1] for case in cases], jobs=8)
        for case, sop in zip(cases, circuits):
            case.append(sop)
js = """
import {readFileSync} from 'node:fs'
const {coreOf} = await import(process.env.SOPLANG_NLU_ROOT + '/lib/syntax.mjs')
for (const [domain, text, gold, ...proposals] of JSON.parse(readFileSync(0, 'utf8'))) {
  const keys = new Set(gold.map(c => coreOf(text, c)).filter(Boolean))
  if (!keys.size) throw Error('invalid reference: ' + text)
  console.log(JSON.stringify(proposals.map(c => c && keys.has(coreOf(text, c)))))
}
"""
results = subprocess.run(['node', '--input-type=module', '-e', js], text=True, input=json.dumps(cases),
                         capture_output=True, check=True)
report = {}
for case, line in zip(cases, results.stdout.splitlines(), strict=True):
    for key in ('all', case[0]):
        count = report.setdefault(key, Counter())
        count['texts'] += 1
        for name, match in zip(readers, json.loads(line)):
            count[name + '_valid'] += match is not None
            count[name + '_match'] += bool(match)
print(json.dumps(report, indent=2))
