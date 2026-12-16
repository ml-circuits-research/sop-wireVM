"""Read missing utterances once, keeping circuits under the external reader cache."""
import random

from prefixes import Readings, READER, SPLITS, source

r = Readings('rvss')
assert r.cache_key == READER
missing = set()
for split in SPLITS:
    _, rows = source(split)
    missing.update(word for _, turns in rows for word, _ in turns if word not in r.known)
words = sorted(missing)
random.Random(3101).shuffle(words)
print('Missing utterances', len(words), flush=True)
r.read(words, jobs=18, chunk=450)
print('New readings', r.fresh, flush=True)
