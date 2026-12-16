"""Link past spoken effects to the pinned observations without forwarding future labels."""
import json
from streams import PATH, ROOT, half, key, orient

from source import files, sha, text
from observations import load
from wirevm.reading import Readings

def inputs(name):
    data = load(name)
    r = Readings('rvss')
    profile = json.loads((ROOT.parent/'discourse'/'source.json').read_text())
    if r.cache_key != profile['reader']:
        raise ValueError('reader mismatch')
    # Only earlier, held-out-from-scoring examples supply an observed reply.
    chosen = {key(row) for row in data['rows'] if name == 'train' or not half(row)}
    replies = {}
    words = set()
    for _, filename, rows in files((name,)):
        if filename == 'schema.json':
            words.update(' '.join(c['description'].split()) for s in rows for c in s['slots']+s['intents'])
            continue
        for d in rows:
            for i,t in enumerate(d['turns']):
                if t['speaker'] != 'USER':
                    continue
                words.add(text(t))
                location = d['dialogue_id'], i
                if location in chosen:
                    replies[location] = text(d['turns'][i+1])
    assert replies.keys() == chosen
    assert sha(json.dumps([(w, r.known[w]) for w in sorted(words)]).encode()) == profile[name]['digest']
    return data, replies, r.known


def test_rows():
    return [r for r in load('test')['rows'] if half(r)]
