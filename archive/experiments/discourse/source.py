"""Read a service dialogue as alternating user circuits and observed system actions."""
from pathlib import Path
from functools import lru_cache
import hashlib
import json
import os
import tarfile
import time
from experiments.e37_planning.services import source
from wirevm.reading import Readings

HERE = Path(__file__).parent
CACHE = Path(os.environ.get('E', '../external-data/wirevm/discourse'))
SPLITS = ('train', 'test')


def sha(data):
    return hashlib.sha256(data).hexdigest()


@lru_cache(None)
def verify():
    fingerprint = json.loads((HERE.parent/'e37_planning/services.json').read_text())['archive_sha256']
    if sha(source.read_bytes()) != fingerprint:
        raise ValueError('source differs from frozen service archive')
    return fingerprint


def files(splits=SPLITS):
    verify()
    with tarfile.open(source, 'r|gz') as archive:
        for m in archive:
            path = m.name.split('/')
            if len(path) == 3 and path[1] in splits and path[2].endswith('.json'):
                if path[2].startswith('dialogues_') or path[2] == 'schema.json':
                    yield path[1], path[2], json.load(archive.extractfile(m))


def text(t):
    return ' '.join(t['utterance'].split())


def read():
    start = time.monotonic()
    reader = Readings('rvss')
    texts = {s: set() for s in SPLITS}
    for s, name, rows in files():
        if name == 'schema.json':
            for service in rows:
                for item in service['slots'] + service['intents']:
                    texts[s].add(' '.join(item['description'].split()))
        else:
            for d in rows:
                texts[s].update(text(t) for t in d['turns'] if t['speaker'] == 'USER')
    jobs = int(os.environ.get('JOBS', 12))
    report = dict(archive=verify(), reader=reader.cache_key)
    for s in SPLITS:
        words = sorted(texts[s])
        missing = [w for w in words if w not in reader.known]
        print(s, len(words), len(missing), reader.cache_key, flush=True)
        block = jobs*600
        for i in range(0, len(missing), block):
            batch = missing[i:i+block]
            reader.read(batch, jobs=jobs, chunk=600)
            print(s, i+len(batch), len(missing), round(time.monotonic()-start), flush=True)
        report[s] = dict(texts=len(words), unreadable=sum(not reader.known[w] for w in words),
                         digest=sha(json.dumps([(w, reader.known[w]) for w in words]).encode()))
    (HERE/'source.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    read()
