"""Generate the large English spaCy-direct cache under the same syntax API."""
import json
import random
from time import monotonic

from prefixes import Readings, OUT, SPLITS, source, sha

if __name__ == '__main__':
    words = sorted({u for s in SPLITS for _, turns in source(s)[1] for u, _ in turns})
    random.Random(3101).shuffle(words)
    engine = Readings('spacy-direct')
    assert engine.cache_key == 'spacy-direct-en_core_web_lg'
    start = monotonic()
    readings = engine.read(words, jobs=16, chunk=4000)
    stats = dict(name=engine.cache_key, total=len(words), fresh=engine.fresh,
                 seconds=monotonic()-start, unreadable=sum(not x for x in readings),
                 digest=sha(json.dumps(list(zip(words, readings))).encode()))
    dest = OUT/'direct-time.json'
    if dest.exists():
        prior = json.loads(dest.read_text())
        assert prior['digest'] == stats['digest']
    if engine.fresh == len(words) or not dest.exists():
        dest.write_text(json.dumps(stats, indent=2)+'\n')
    print(stats)
