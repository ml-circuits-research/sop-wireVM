"""How often does a user message hold a request by the reader's own marking, and a nominal that points back?

Counts on published readings (rVSS), no model:
  toolVSS/persona-sample-v1 + persona-readings-v1    the 5,000 isolated SODA messages of E75 and E79
  toolVSS/response-history-long-inputs-v1            the 20 longer conversations of E66 and E79 (ten turns of one speaker)

    python3 count_exits.py <sop-llm-dataset checkout>
"""
import collections
import csv
import glob
import gzip
import re
import sys

csv.field_size_limit(10 ** 9)
ROOT = sys.argv[1]
WIRE = re.compile(r'(?:^|\s)@(\S+) (\S+)((?: \S+=(?:"(?:[^"\\]|\\.)*"|\S+))*)')
SLOT = re.compile(r' (\S+?)=("(?:[^"\\]|\\.)*"|\S+)')
POINTING = {'he', 'she', 'it', 'they', 'him', 'her', 'them', 'this', 'that', 'these', 'those'}
PRONOUNS = POINTING | {'i', 'you', 'we', 'me', 'us', 'what', 'who', 'which', 'one', 'there', 'here', 'something',
                       'anything', 'nothing', 'everything', 'someone', 'anyone', 'everyone', 'myself', 'yourself'}


def rows(domain):
    for path in sorted(glob.glob(f'{ROOT}/dataset/toolVSS/{domain}/part-*.csv.gz')):
        with gzip.open(path, 'rt', newline='') as fh:
            yield from csv.DictReader(fh)


def wires(sop):
    return [(m.group(1), m.group(2), [(k, v.strip('"')) for k, v in SLOT.findall(m.group(3))])
            for m in WIRE.finditer(sop or '')]


def forms(ws):
    return [v for _, kind, slots in ws if kind == 'syntax.clause' for k, v in slots if k == 'form']


def words(ws, keys=('head', 'dependent')):
    return {v.lower() for _, kind, slots in ws if kind == 'syntax.nominal' for k, v in slots if k in keys}


texts = {r['uid']: r['text'] for r in rows('persona-sample-v1')}
read = collections.defaultdict(list)
for r in rows('persona-readings-v1'):
    read[r['uid']].append(wires(r['syntax']))
c = collections.Counter()
for uid in texts:
    sentences = read.get(uid, [])
    found = [f for ws in sentences for f in forms(ws)]
    ask, tell = 'interrogative' in found, 'imperative' in found
    c['an unread sentence'] += (not sentences) or any(not ws for ws in sentences)
    c['an interrogative clause'] += ask
    c['an imperative clause'] += tell
    c['either'] += ask or tell
    c['an interrogative clause and "you" or "your" in a nominal'] += ask and bool(
        set().union(*(words(ws) for ws in sentences)) & {'you', 'your', 'yours'})
print(f'isolated messages: {len(texts)}')
for k, v in c.items():
    print(f'  {k}: {v} ({100 * v / len(texts):.1f}%)')

turns = collections.defaultdict(lambda: collections.defaultdict(list))
for r in rows('response-history-long-inputs-v1'):
    turns[r['uid']][int(r['turn'])].extend(wires(r['syntax']))
t = collections.Counter()
for uid, conversation in turns.items():
    earlier = set()
    for index in sorted(conversation):
        ws = conversation[index]
        heads = words(ws, ('head',))
        content = heads - PRONOUNS
        t['turns'] += 1
        t['turns with an interrogative or imperative clause'] += bool({'interrogative', 'imperative'} & set(forms(ws)))
        if index:
            t['later turns'] += 1
            t['later turns: a content head already used in an earlier turn of the same speaker'] += bool(content & earlier)
            t['later turns: a third-person or pointing pronoun as head'] += bool(heads & POINTING)
            t['later turns: either'] += bool(content & earlier or heads & POINTING)
        earlier |= content
print(f'longer conversations: {len(turns)}')
for k, v in t.items():
    print(f'  {k}: {v}')
