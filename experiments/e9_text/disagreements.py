"""Export differing readings for later blind review. Keep training snapshots unchanged."""
from collections import Counter
import json
import os
import random
import subprocess
from pathlib import Path

from wirevm import corpus, reading

pilot = {s: c for _, _, turns in corpus.load('soda-pilot') for t in turns
         for s, c in zip(t['texts'], t['circuits'])}
texts = random.Random(1).sample(sorted(pilot), 256)
spacy = reading.Readings('spacy-direct').read(texts, jobs=8)
brain = reading.Readings('brainvss').read(texts, jobs=8)
cases = [[s, pilot[s], a, b] for s, a, b in zip(texts, spacy, brain)]
js = """
import {readFileSync} from 'node:fs'
const {coreOf} = await import(process.env.SOPLANG_NLU_ROOT + '/lib/syntax.mjs')
for (const [text, ...outputs] of JSON.parse(readFileSync(0, 'utf8'))) {
  const keys = outputs.map(sop => sop && coreOf(text, sop))
  console.log(JSON.stringify(keys.map(v => v ? keys.indexOf(v) : -1)))
}
"""
result = subprocess.run(['node', '--input-type=module', '-e', js], input=json.dumps(cases), text=True,
                        capture_output=True, check=True)
counts = Counter()
rows = []
for case, line in zip(cases, result.stdout.splitlines(), strict=True):
    labels = json.loads(line)
    counts[str(labels)] += 1
    if labels != [0, 0, 0]:
        rows.append([(c or '').replace('\n', ' ') for c in case] + labels)
out = corpus.ROOT / 'review-soda'
out.mkdir(exist_ok=True)
corpus.write_csv(out / 'pending.csv', [('text', 'rvss', 'spacy_direct', 'brainvss', 'r_group', 's_group', 'b_group'), *rows])
print(json.dumps(dict(sample=len(cases), pending=len(rows), equivalence=counts), indent=2))
