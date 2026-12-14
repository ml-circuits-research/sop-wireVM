"""One validated sentence per CSV row. Reconstruct training tasks at load time."""
import csv
import gzip
import os
import hashlib
import itertools
import json
import re
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from . import reading

ROOT = Path(__file__).resolve().parents[1] / 'dataset'
HEADER = ('item', 'split', 'turn', 'role', 'sentence', 'text', 'sop')


# soplang-nlu requires a physical line for every wire. Skip quoted strings, including escaped quotes.
WIRE_BREAK = re.compile(r'"(?:[^"\\]|\\.)*"| (?=@)')


def multiline(sop):
    return WIRE_BREAK.sub(lambda m: '\n' if m[0] == ' ' else m[0], sop)


def folder(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', name):
        raise ValueError('invalid dataset name')
    return ROOT / name


def external(name):
    return (name in ('soda-pilot', 'soda-spacy-v1', 'simple-everyday-v1', 'everyday-jokes-v1', 'everyday-riddles-v1')
            or bool(re.fullmatch(r'scale-soda-[0-9]{4}|knowledge-(objects|wiki|humor|dialog)-v1', name))
            or bool(re.fullmatch(r'scene-(activity|travel|animals|belongings|events)-v1', name))
            or bool(re.fullmatch(r'facts-(culture|food|nature|other|places|science|society|sports|technology)-v1', name))
            or bool(re.fullmatch(r'(enwiki|breadth)-(culture|food|nature|other|places|science|society|sports|technology)-v1', name))
            or bool(re.fullmatch(r'breadth-(culture|food|nature|other|places|science|society|sports|technology)-(spacy-direct|rvss|brainvss)-v2', name))
            or bool(re.fullmatch(r'commons-(isa|capableof|usedfor|atlocation|hasproperty|hasa|madeof)-v1', name))
            or bool(re.fullmatch(r'skills-(order|fields|updates|roles|constraints|relations|knowledge|feelings|conversation|repair)-v1', name)))


def compressed_folder(name):
    """The sibling repository stores compressed parts. Local manifests pin the expected content."""
    folder(name)
    if not external(name):
        raise ValueError('not an external dataset')
    root = Path(os.environ.get('SOP_LLM_DATASET', ROOT.parent.parent / 'sop-llm-dataset'))
    return root / 'dataset' / name


def parts(name):
    path = folder(name)
    files = sorted(path.glob('part-*.csv'))
    if files or not external(name):
        return files
    archive = compressed_folder(name)
    if not (archive / 'manifest.csv.gz').exists():
        raise FileNotFoundError(f'Missing {name} in {archive}. Clone sop-llm-dataset or set SOP_LLM_DATASET.')
    if gzip.decompress((archive / 'manifest.csv.gz').read_bytes()) != (path / 'manifest.csv').read_bytes():
        raise ValueError(f'{name} compressed manifest differs from the pinned manifest')
    return sorted(archive.glob('part-*.csv.gz'))


def open_part(path, mode='rb', **kwargs):
    return gzip.open(path, mode, **kwargs) if path.suffix == '.gz' else path.open(mode, **kwargs)


def write_csv(path, rows):
    with path.open('w', encoding='utf8', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        for i, row in enumerate(rows):
            if i >= 1000 or any(re.search(r'[\r\n]', str(cell)) for cell in row):
                raise ValueError('CSV must have at most 1000 single-line records')
            writer.writerow(row)


def save(name, rows, metadata):
    target = folder(name)
    target.mkdir(exist_ok=True, parents=True)
    rows = iter(rows)
    with TemporaryDirectory(dir=target) as tmp:
        parts = []
        while chunk := list(itertools.islice(rows, 999)):
            part = Path(tmp) / f'part-{len(parts):05}.csv'
            write_csv(part, [HEADER, *chunk])
            parts.append(part)
        if not parts:
            raise ValueError('empty dataset')
        digest = hashlib.sha256()
        for part in parts:
            digest.update(part.read_bytes())
        manifest = dict(metadata, parts=len(parts), sha256=digest.hexdigest())
        write_csv(Path(tmp) / 'manifest.csv', [manifest.keys(), manifest.values()])
        for part in parts:
            part.replace(target / part.name)
        for old in target.glob('part-*.csv'):
            if (Path(tmp) / old.name) not in parts:
                old.unlink()
        (Path(tmp) / 'manifest.csv').replace(target / 'manifest.csv')
    return manifest


def load(name):
    path = folder(name)
    with (path / 'manifest.csv').open(encoding='utf8') as f:
        meta = next(csv.DictReader(f))
    files = parts(name)
    digest = hashlib.sha256()
    for file in files:
        with open_part(file) as stream:
            digest.update(stream.read())
    if len(files) != int(meta['parts']) or digest.hexdigest() != meta['sha256']:
        raise ValueError(f'{name} does not match its manifest')

    def sentences():
        for file in files:
            with open_part(file, 'rt', encoding='utf8', newline='') as f:
                yield from csv.DictReader(f)

    for item, group in itertools.groupby(sentences(), lambda r: r['item']):
        turns = []
        for _, batch in itertools.groupby(group, lambda r: r['turn']):
            records = list(batch)
            turns.append(dict(role=records[0]['role'], circuits=[multiline(r['sop']) for r in records],
                              texts=[r['text'] for r in records], text=' '.join(r['text'] for r in records)))
        yield item, records[0]['split'], turns


def tasks(name, window=6):
    for _, split, turns in load(name):
        base = dict(source=name, split=split)
        for t in turns:
            for text, sop in zip(t['texts'], t['circuits']):
                if sop:
                    yield dict(base, task='realize', text=text, input=sop)
        if not all(all(t['circuits']) for t in turns):
            continue
        if not turns[0]['role']:
            t = turns[0]
            if len(t['circuits']) < 2:
                continue
            if split == 'train':
                yield dict(base, task='document', text=t['text'], circuits=t['circuits'])
            else:
                for k in range(1, len(t['circuits'])):
                    yield dict(base, task='continue', context=t['circuits'][max(0, k-8):k],
                               output=t['circuits'][k], text=t['texts'][k])
        elif len(turns) >= 2:
            if split == 'train':
                yield dict(base, task='dialogue', turns=turns)
            else:
                for k in range(1, len(turns)):
                    yield dict(base, task='reply', context=turns[max(0, k-window):k], turn=turns[k])


def build(path, name, licence, limit, jobs, field=None):
    from .textdata import sentences, split_of
    items, skipped = {}, Counter()
    with open(path, encoding='utf8') as f:
        for line in itertools.islice(f, limit):
            row = json.loads(line)
            turns = row['turns'] if field is None else [dict(role='', text=row[field])]
            cut = [(t['role'], sentences(re.sub(r'\s+', ' ', t['text']))) for t in turns]
            if not cut or any(not ss for _, ss in cut):
                skipped['empty'] += 1
                continue
            key = json.dumps(cut) if field is None else row[field]
            if key in items:
                skipped['duplicate'] += 1
            items[key] = cut
    texts = list(dict.fromkeys(s for turns in items.values() for _, ss in turns for s in ss))
    circuits = dict(zip(texts, reading.read(texts, jobs=jobs)))
    records = []
    for key, turns in items.items():
        split = split_of(key)
        index = hashlib.sha256(key.encode()).hexdigest()[:20]
        if not all(circuits[s] for _, ss in turns for s in ss):
            skipped['incomplete'] += 1
        for i, (role, ss) in enumerate(turns):
            for j, s in enumerate(ss):
                records.append((index, split, i, role, j, s, (circuits[s] or '').replace('\n', ' ')))
    if not any(circuits.values()):
        raise ValueError('no valid readings')
    meta = save(name, records, dict(source=Path(path).name, licence=licence, reader=reading.reader_name(), release=reading.store().cache_key,
                                    items=len(items), sentences=len(records), distinct=len(texts),
                                    invalid=sum(not c for c in circuits.values()), **skipped))
    counts = Counter(r['task'] + '/' + r['split'] for r in tasks(name))
    return dict(meta, counts=dict(counts), rows=sum(counts.values()), skipped=dict(skipped))
