"""A restricted dialogue pilot. At inference only the training partition supplies possible continuations."""
import argparse
import json
import random
from pathlib import Path

from . import decode_nl, reading, textdata, vss, wireseq
from .sop import parse


def readback(decoder, circuits, jobs):
    """A candidate passes only if the reader accepts the realised text and returns the same circuit up to IDs."""
    texts = [decoder.decode(sop)[0] for sop in circuits]
    found = reading.read(texts, jobs=jobs)
    def key(sop):
        return wireseq.wires_to_tokens(parse(sop))
    return {sop: bool(c) and key(c) == key(sop) for sop, c in zip(circuits, found)}


def compare(model, data, jobs, seed):
    decoder = decode_nl.load(model / 'decodeNL.zip')
    blocks = list(vss.groups(data, seed))
    circuits = list(dict.fromkeys(c for block in blocks for _, t in block for c in t['circuits']))
    passing = readback(decoder, circuits, jobs)
    enc, net = vss.load(model / 'wireVSS.zip')
    return dict(seed=seed, circuits=len(circuits), same_after_readback=sum(passing.values()),
                wireVSS=vss.evaluate(enc, net, blocks), searchVSS=vss.evaluate(enc, net, blocks, passing))


def respond(model, data, question, strategy, seed, jobs):
    texts = textdata.sentences(question)
    inputs = reading.read(texts)
    if not inputs or not all(inputs):
        raise ValueError('no complete syntax reading for this input')
    pool = [(ts[0], ts[1]) for _, split, ts in data if split == 'train' and len(ts) > 1]
    role = pool[0][0]['role']
    context = [dict(role=role, texts=texts, circuits=inputs)]
    enc, net = vss.load(model / (('wireVSS' if strategy == 'searchVSS' else strategy) + '.zip'))
    decoder = decode_nl.load(model / 'decodeNL.zip')
    choices = [t for _, t in pool if len(enc.turn(t)) <= vss.LIMIT]
    random.Random(seed).shuffle(choices)
    scores = []
    for i in range(0, len(choices), 32):
        scores.extend(vss.rank(enc, net, context, choices[i:i+32]))
    order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:8]
    if strategy == 'searchVSS':
        passing = readback(decoder, list(dict.fromkeys(c for i in order for c in choices[i]['circuits'])), jobs)
        order = [i for i in order if all(passing[c] for c in choices[i]['circuits'])]
    if not order:
        return dict(abstained=True)
    circuits = choices[order[0]]['circuits']
    return dict(abstained=False, reply=' '.join(decoder.decode(c)[0] for c in circuits), circuits=circuits)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--models', type=Path, required=True)
    ap.add_argument('--data', default='soda-pilot')
    ap.add_argument('--jobs', type=int, default=1)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--strategy', choices=['wireVSS', 'circuitVSS', 'searchVSS'], default='wireVSS')
    ap.add_argument('--ask')
    a = ap.parse_args()
    from . import corpus
    import csv
    with (corpus.folder(a.data.split(',')[0]) / 'manifest.csv').open() as fh:
        if next(csv.DictReader(fh))['release'] != reading.store().cache_key:
            ap.error('choose the same reader and model as the corpus')
    names = a.data.split(',')
    data = vss.complete(names[0])
    if not a.ask:
        data.extend(row for n in names[1:] for row in vss.complete(n) if row[1] == 'train')
    if a.ask:
        result = respond(a.models, data, a.ask, a.strategy, a.seed, a.jobs)
    else:
        result = compare(a.models, data, a.jobs, a.seed)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
