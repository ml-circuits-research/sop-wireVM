"""Whitespace words. Source counts precede filtering, training counts follow splitting and filtering."""
import json
import os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import pyarrow.parquet as pq
from wirevm import corpus

D = Path(os.environ.get('WIREVM_DATA', '../external-data/wirevm'))
here = Path(__file__).parent / 'spacy-v1'


def raw(path):
    soda = path.name == 'train.parquet'
    field = 'dialogue' if soda else 'messages'
    n = turns = words = 0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=2048, columns=[field]):
        for seq in batch.column(0).to_pylist():
            n += 1
            turns += len(seq)
            words += sum(len((x if soda else x['content']).split()) for x in seq)
    return dict(items=n, turns=turns, words=words, file=path.name)


def processed(name):
    words = items = turns = 0
    for _, split, seq in corpus.load(name + '-spacy-v1'):
        if split != 'train' or not all(all(t['circuits']) for t in seq) or (len(seq) < 2 and seq[0]['role']):
            continue
        items += 1
        turns += len(seq)
        words += sum(len(t['text'].split()) for t in seq)
    return dict(items=items, turns=turns, words=words)


if __name__ == '__main__':
    files = [D / 'train.parquet', *sorted(D.glob('train-?????-of-00004.parquet'))]
    if len(files) != 5:
        raise SystemExit('run spark/fetch-chat.sh inventory first')
    with ProcessPoolExecutor(6) as pool:
        raw_counts = list(pool.map(raw, files))
        names = ('soda','smoltalk','stories')
        train = dict(zip(names, pool.map(processed, names)))
    words = sum(d['words'] for d in train.values())
    seconds = {m: json.loads((here / (m+'.json')).read_text())[m]['train_and_pack_seconds']
               for m in ('wireVSS','circuitVSS','text')}
    seconds['prepare'] = sum(json.loads((here / 'data.json').read_text())['seconds'].values())
    print(json.dumps(dict(raw=raw_counts, raw_words=sum(d['words'] for d in raw_counts), train=train, train_words=words,
                          hours_linear={str(n): {m: round(n/words*t/3600, 2) for m,t in seconds.items()}
                                        for n in (30000000, 100000000, 300000000, 500000000)}), indent=2))
