"""Read the SGD development split, previously unused for next-call projection."""
import json
import os
import time
from pathlib import Path

from source import files, sha, text, verify
from data import pairs
from wirevm.reading import Readings

ROOT = Path(__file__).parent


def messages():
    items = set()
    for _, name, rows in files(('dev',)):
        if name == 'schema.json':
            items.update(' '.join(f['description'].split()) for s in rows for f in s['slots']+s['intents'])
        else:
            items.update(text(t) for d in rows for t, _ in pairs(d))
    return sorted(items)


def read(prepare=False):
    start = time.monotonic()
    reader = Readings('rvss')
    items = messages()
    if prepare:
        missing = [w for w in items if w not in reader.known]
        print(reader.cache_key, len(items), len(missing), flush=True)
        jobs = int(os.getenv('JOBS', 12))
        for i in range(0, len(missing), jobs*500):
            block = missing[i:i+jobs*500]
            reader.read(block, jobs=jobs, chunk=500)
            print(i+len(block), len(missing), round(time.monotonic()-start), flush=True)
    manifest = dict(archive=verify(), reader=reader.cache_key, texts=len(items),
                    failed=sum(not reader.known[w] for w in items),
                    sha256=sha(json.dumps([(w, reader.known[w]) for w in items]).encode()))
    dest = ROOT/'reserve.json'
    if prepare and not dest.exists():
        dest.write_text(json.dumps(manifest, indent=2)+'\n')
    if manifest != json.loads(dest.read_text()):
        raise ValueError('reader evidence changed')
    return reader.known


if __name__ == '__main__':
    read(True)
