"""Generate and reopen a separate, synthetic question-and-continuation corpus."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from experiments.bulk.training.generate import (  # same split and archive contract
    SPLITS, PALETTE, ask, digest, read, read_archive, unique, write_shards,
)

SOURCE = 'questions-generated-v1'
BULK = ROOT / 'experiments/bulk/training'
LABELS = BULK / 'labels.csv'
CONTRACT = ROOT / 'schemas/tools/extensions/questions/ops.sop'


def fold(s):
    return re.sub('[^a-z0-9]', '', s.casefold())


def offers(seed, train_per_form, eval_per_form):
    cases = list(read(HERE / 'scenarios.csv'))
    patterns = list(read(HERE / 'forms.csv'))
    names = list(read(HERE / 'people.csv'))
    labels = list(read(LABELS))
    unique((r['family'] for r in cases), 'family')
    unique((r['key'] for r in patterns), 'action')
    unique([r[k] for r in names for k in ('name', 'city')] + [r['label'] for r in labels], 'value')
    unique((fold(re.sub(r'[{]\w+[}]', 'variable', v))
            for row in patterns for k, v in row.items() if k != 'key'), 'wording')
    forms = {r['key']: r for r in patterns}
    if any({r['split'] for r in rows} != set(SPLITS) for rows in (labels, names)):
        raise ValueError('Unknown or missing split')
    palette = [r['reference'].split('.')[-1] for r in read(PALETTE) if r['base'] == '1']
    # Only this module's synthetic wording and name pools can supply text.
    for template in ('trainA', 'trainB', 'dev', 'test'):
        split = 'train' if template.startswith('train') else template
        pool = [r['label'] for r in labels if r['split'] == split]
        people = [r for r in names if r['split'] == split]
        for family in cases:
            for pause in range(4):
                start = family['before'].split()
                middle = ['pause' + str(i+1) for i in range(pause)]
                steps = start + middle + family['after'].split()
                key = f"{template}-{family['family']}-{pause}"
                for i in range(train_per_form if split == 'train' else eval_per_form):
                    sid = digest(f'{SOURCE}|{seed}|{key}|{i}'.encode())
                    rng = random.Random(sid)
                    n = rng.choice((7, 8, 11))
                    board = rng.sample(pool, n + 1)
                    values = dict(zip('abcdefg', rng.sample(board[:n], 7)))
                    name, first, second = rng.sample(people, 3)
                    old, other, paint = rng.sample(palette, 3)
                    values.update(name=name['name'], city=rng.choice(people)['city'],
                                  p=first['name'], q=second['name'], fresh=board[n], paint=paint)
                    texts = [forms[action][template].format(**values) for action in steps]
                    meta = dict(source=SOURCE, session=sid, split=split, family=family['family'],
                                template=key, replicate=str(i))
                    yield meta, dict(texts=texts, steps=steps, labels=board[:n], colors=[old, other],
                                     values=values, pause=pause)


def worker():
    env = dict(os.environ, CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
               OPENBLAS_NUM_THREADS='1', SOP_NLU_RVSS_DEVICE='cpu')
    return subprocess.Popen(['node', HERE / 'worker.mjs'], cwd=ROOT, env=env, text=True,
                            encoding='utf-8', stdin=subprocess.PIPE, stdout=subprocess.PIPE)


def generate(args):
    folder = args.output
    setup = dict(seed=args.seed, train_per_form=args.train_per_form, eval_per_form=args.eval_per_form)
    if min(args.train_per_form, args.eval_per_form) < 1:
        raise ValueError('Samples per form must be positive')
    paths = [HERE / 'generate.py', *HERE.glob('*.csv'), *HERE.glob('*.mjs'), PALETTE, LABELS,
             BULK / 'generate.py', HERE.parent / 'cases.mjs', CONTRACT]
    sources = {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in paths}
    frozen = defaultdict(list)
    if args.verify:
        edition = json.loads((folder / 'edition.json').read_text())
        setup = edition['setup']
        if (edition['source'] != SOURCE or edition['sources'] != sources or
                digest((folder / 'manifest.csv').read_bytes()) != edition['manifest_sha256']):
            raise ValueError('Source or manifest mismatch')
        for row in read_archive(folder, edition):
            frozen[row['session']].append(row)
    elif folder.exists():
        raise FileExistsError('Use a new destination or --verify')

    shards = defaultdict(list)
    stats = {s: Counter() for s in SPLITS}
    families = {s: Counter() for s in SPLITS}
    operations = {s: Counter() for s in SPLITS}
    pauses = {s: Counter() for s in SPLITS}
    actions = {s: Counter() for s in SPLITS}
    requests = {s: set() for s in SPLITS}
    shapes = {s: set() for s in SPLITS}
    faults = Counter()
    declared = set(re.findall(r'^@(tool[.][^ ]+) core[.]type ', CONTRACT.read_text(), re.M))
    with worker() as proc:
        try:
            runtime = ask(proc)
            if args.verify and runtime != edition['runtime']:
                raise ValueError('Runtime mismatch')
            for meta, sample in offers(**setup):
                split, sid = meta['split'], meta['session']
                s = stats[split]
                s['sessions_offered'] += 1
                s['turns_offered'] += len(sample['steps'])
                bundle = frozen.pop(sid) if args.verify else None
                rerun = bundle if bundle and 'example' in bundle[0] else None
                result = ask(proc, sample=sample, saved=rerun)
                if 'fault' in result:
                    f = result['fault']
                    f['turn'] = str(f['turn'])
                    faults[f['phase']] += 1
                    s['sessions_refused'] += 1
                    group = [{**meta, **f}]
                    part = 'diagnostics'
                else:
                    part = 'data'
                    group = [{**meta, 'example': 'target', **row} for row in result['rows']]
                    s['sessions_accepted'] += 1
                    families[split][meta['family']] += 1
                    pauses[split][str(sample['pause'])] += 1
                    actions[split].update(sample['steps'])
                    s['sessions_two_open'] += any(a['open'] == 2 for a in result['effects'])
                    s['sessions_long'] += any(i >= 10 and a['prior'] > 100
                                              for i, a in enumerate(result['effects']))
                    for row, audit in zip(group, result['effects'], strict=True):
                        s['targets'] += 1
                        s['prior_10'] += int(row['turn']) >= 10
                        s['prior_100_wires'] += audit['prior'] > 100
                        s['prior_both'] += int(row['turn']) >= 10 and audit['prior'] > 100
                        s['active_claim_and_board'] += audit['mixed']
                        s['answers'] += audit['delivered']
                        s['resumed_after_gap'] += audit['detour']
                        s['multiple_answers'] += audit['delivered'] > 1
                        s['max_prior_wires'] = max(s['max_prior_wires'], audit['prior'])
                        s['max_positions'] = max(s['max_positions'], int(row['positions']))
                        pattern = tuple(re.findall(r'@t\d+ (tool[.][^ ]+)', row['calls']))
                        if not pattern:
                            raise ValueError('No supervised calls')
                        shapes[split].add(pattern)
                        operations[split].update(pattern)
                        requests[split].add(fold(row['text']))
                if args.verify and group != bundle:
                    raise ValueError(f'Replay drift in {sid}')
                if not args.verify:
                    shards[part, split].append(group)
        finally:
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError('JS worker failed')
    if frozen:
        raise ValueError('Unexpected sessions in archive')
    for split in SPLITS:
        if any(requests[split] & requests[k] for k in SPLITS if k != split):
            raise ValueError('Identical wording across splits')
        if not requests[split]:
            raise ValueError('No targets for ' + split)
        stats[split].update(distinct_requests=len(requests[split]), distinct_sequences=len(shapes[split]),
                            question_operations=len(declared.intersection(operations[split])))
    report = dict(stats=stats, accepted_by_family=families, operations=operations,
                  by_pause=pauses, steps=actions, failures=faults)
    if args.verify:
        if report != edition['observations']:
            raise ValueError('Recomputed report does not match verified archive')
    else:
        folder.mkdir(parents=True)
        edition = dict(source=SOURCE, setup=setup, sources=sources, runtime=runtime, observations=report,
                       manifest_sha256=write_shards(folder, shards, runtime))
        (folder / 'edition.json').write_text(json.dumps(edition, indent=2, sort_keys=True) + '\n')
    print(json.dumps(dict(verified=args.verify, stats=stats, faults=faults,
                          manifest=edition['manifest_sha256']), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--seed', type=int, default=731)
    parser.add_argument('--train-per-form', type=int, default=4)
    parser.add_argument('--eval-per-form', type=int, default=1)
    parser.add_argument('--verify', action='store_true')
    generate(parser.parse_args())
