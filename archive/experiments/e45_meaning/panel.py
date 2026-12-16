"""Controlled reformulations and hard negatives from archived paired worlds."""
import csv
import gzip
import hashlib
import io
import os
from pathlib import Path
from wirevm.reading import Readings
from wirevm.corpus import multiline

ROOT = Path(__file__).parent
BASE = Path(os.environ.get('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset/toolVSS/bindings-v1'
VERBS = {'owns':('own','owned','helps'), 'helps':('help','helped','admires'),
         'admires':('admire','admired','owns')}


def rows():
    raw = gzip.decompress((BASE/'manifest.csv.gz').read_bytes())
    assert raw == Path('dataset/toolVSS/bindings-v1/manifest.csv').read_bytes()
    for part in csv.DictReader(raw.decode().splitlines()):
        data = gzip.decompress((BASE/part['part']).read_bytes())
        assert hashlib.sha256(data).hexdigest()==part['sha256_uncompressed']
        yield from csv.DictReader(io.StringIO(data.decode()))


def panel():
    for r in rows():
        facts = [r[k] for k in 'abcd']
        name = r['decoded'].rstrip('.')
        verb = r['prompt'].split()[1]
        triples = [s[:-1].split() for s in facts if s.split()[1]==verb]
        pet, = [y for x,_,y in triples if x==name]
        other, = [x for x,_,y in triples if x!=name]
        stem, passive, alternative = VERBS[verb]
        probes = dict(reference=f'{name} {verb} {pet}.', passive=f'{pet} is {passive} by {name}.',
                      short=r['decoded'], reversed=f'{pet} {verb} {name}.',
                      negated=f'{name} does not {stem} {pet}.', actor=f'{other} {verb} {pet}.',
                      relation=f'{name} {alternative} {pet}.')
        yield r['group'], [multiline(r[k]) for k in ('a_sop','b_sop','c_sop','d_sop','query')], probes


def read(examples):
    texts = sorted({s for _,_,probes in examples for s in probes.values()})
    reader = Readings('rvss')
    circuits = reader.read(texts, jobs=6, chunk=96)
    print('read',len(circuits),'failed',sum(not c for c in circuits),flush=True)
    return dict(zip(texts,circuits))


if __name__=='__main__':
    read(list(panel()))
