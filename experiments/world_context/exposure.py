"""Join corpus coverage to measured optimizer exposures, one row per tool."""
import csv
import gzip
import io
import json
import os
from hashlib import sha256
from pathlib import Path
import numpy as np

from bank import require
from train import DEST, source, sha
from retention import restore_mix
from steps import schedule

ROOT = Path(os.environ['WORKDIR'])
HERE = Path(__file__).resolve().parent
CAT = HERE.parent/'use_cases'/'results'
DATA = HERE.parents[2]/'sop-llm-dataset'/'dataset'/'assistant'


def read(path):
    return json.loads(path.read_bytes())


def by_case(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    result = {r['case']: r for r in rows}
    require(len(result) == len(rows), 'Duplicate coverage row')
    return result


def counts(gold, mask, ops):
    """Count at most once per supervised request, even if a tool repeats."""
    stop = gold[gold[:, 2] == 0, 0]
    require(np.array_equal(stop, np.arange(len(mask))), 'Missing or duplicate STOP')
    take = mask[gold[:, 0]] & (gold[:, 2] > 0)
    ids = gold[take, 0].astype(np.int64)*len(ops) + gold[take, 2]
    require((gold[take, 2] < len(ops)).all(), 'Unknown operation')
    bins = np.bincount(np.unique(ids) % len(ops), minlength=len(ops))
    return dict(zip(ops[1:], map(int, bins[1:]), strict=True))


def main():
    base = by_case(CAT/'matrix.csv')
    extra = by_case(CAT/'operations.csv')
    manifest, menu = source('typed')
    ops = menu['ops']
    require(len(extra) == 95 and len(ops) == 67 and set(ops[1:]) <= extra.keys(), 'Menu drift')
    path = DEST/'typed/wire.npz'
    require(sha(path) == manifest['arrays']['wire.npz'], 'Typed cache changed')
    with np.load(path, allow_pickle=False) as f:
        gold, dev, module = f['gold'], f['dev'], f['module']
    with np.load(ROOT/'pilot.npz', allow_pickle=False) as f:
        selection, extended = f['selection'], f['ids']
    stamps = read(DATA/'editor-context-v1/edition.json')
    require(stamps['base'] == sha(path), 'Source edition mismatch')
    for name, values in [('selection', selection), ('ids', extended)]:
        require(sha256(values.tobytes()).hexdigest() == stamps['pilot'][name], 'Wrong sample')
    common = np.flatnonzero(~dev & (module == 0))
    longer = np.zeros(len(dev), dtype=bool)
    path = DATA/'editor-context-v1/assignments.csv.gz'
    require(sha(path) == stamps['inputs'][path.name], 'Assignment drift')
    cur = 0
    with gzip.open(path, 'rt') as f:
        for r in csv.DictReader(f):
            end = cur + int(r['supervised'])
            longer[common[cur:end]] = r['status'] in ('long', 'alternate', 'catalogue')
            cur = end
    require(cur == len(common) and longer.sum() == 590206, 'Incomplete assignments')
    require(np.array_equal(extended, selection[longer[selection]]), 'Misaligned sample')
    remap, quota = restore_mix(module, dev, selection[~longer[selection]], 89893, manifest['modules'])
    keep = np.zeros(len(dev), dtype=bool)
    keep[remap[selection]] = True
    require(keep.sum() == 84903 and not dev[keep].any(), 'Training count or split')
    sup = read(DATA/'editor-compound-context-v1/edition.json')
    with np.load(ROOT/'compound.npz', allow_pickle=False) as f:
        add = f['gold']
    require(sha256(add.tobytes()).hexdigest() == sup['arrays']['gold'], 'Wrong extra targets')
    raw = gzip.decompress((DATA/'editor-compound-context-v1/bindings.csv.gz').read_bytes())
    require(sha256(raw).hexdigest() == sup['bindings_sha256'], 'Bindings changed')
    bindings = list(csv.DictReader(io.StringIO(raw.decode())))
    require([int(r['slot']) for r in bindings] == list(range(4990)), 'Invalid slots')
    long_add = np.array([int(r['prior_turns']) >= 10 and int(r['prior_wires']) > 100 for r in bindings])
    require(longer[keep].sum() + long_add.sum() == 62931, 'Long exposure mismatch')
    setup = read(DATA/'editor-multipart-steps-v1/edition.json')
    raw = gzip.decompress((DATA/'editor-multipart-steps-v1/prefix-targets.csv.gz').read_bytes())
    require(sha256(raw).hexdigest()==setup['sources']['selection'], 'Setup selection changed')
    turns = list(csv.DictReader(io.StringIO(raw.decode())))
    require(len(turns)==setup['counts']['setup']==1068 and
            all(int(r['turn']) < 10 for r in turns), 'Unexpected long setup history')
    with np.load(ROOT/'steps/supplement.npz', allow_pickle=False) as f:
        earlier = f['gold']
    require(sha256(earlier.tobytes()).hexdigest()==setup['arrays']['gold'], 'Setup targets changed')
    short = selection[~longer[selection]]
    ids = schedule(short[remap[short]==short],len(turns),len(dev))
    removed = ids >= 0
    require(keep[removed].all() and not longer[removed].any(), 'Replaced a long or unused turn')
    for model in ('toolVSS', 'wireVSS'):
        trace = read(ROOT/'runs'/model/'retained/5/training.json')
        data = trace['spec']['data']
        require(trace['turns'] == keep.sum()+len(bindings) and data['quota'] == quota and
                data['mapping'] == sha256(remap.astype('<i4').tobytes()).hexdigest(), 'Wrong training run')
        trial = read(ROOT/'runs'/model/'steps/5/training.json')
        config = trial['spec']['data']
        require(trial['turns']==trace['turns'] and config['setup']==setup['arrays'] and
                config['setup_mapping']==sha256(ids.astype('<i4').tobytes()).hexdigest() and
                all(data[k]==config[k] for k in ('mapping','quota','history','compound')), 'Wrong setup run')
    all_base = counts(gold, ~dev, ops)
    all_long = counts(gold, longer, ops)
    native, native_long = counts(gold, keep, ops), counts(gold, keep & longer, ops)
    presented = counts(add, np.ones(len(bindings), dtype=bool), ops)
    repeat_long = counts(add, long_add, ops)
    lost = counts(gold, removed, ops)
    new = counts(earlier, np.ones(len(turns), dtype=bool), ops)
    rows = []
    for op, r in extra.items():
        b = base.get(op.removeprefix('tool.'), {})
        if op in all_base:
            require(int(b['train']) == all_base[op], 'Different source count '+op)
        row = dict(operation=op, pilot_menu=int(op in all_base))
        for key in ('train', 'dev', 'test', 'supplement', 'simulation'):
            row['base_'+key] = int(b.get(key, 0))
        for key in ('train', 'dev', 'test'):
            row['new_'+key] = int(r[key])
        row.update(base_replayed_long=all_long.get(op, 0),
                   retained_slots=native.get(op, 0)+presented.get(op, 0),
                   retained_long=native_long.get(op, 0)+repeat_long.get(op, 0),
                   of_which_multipart_long=repeat_long.get(op, 0))
        row.update(short_replaced=lost.get(op,0), earlier_turns=new.get(op,0),
                   steps_slots=row['retained_slots']-lost.get(op,0)+new.get(op,0),
                   steps_long=row['retained_long'])
        rows.append(row)
    with (HERE/'results/exposure.csv').open('w') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), 'operations,', sum(r['retained_slots'] > 0 for r in rows), 'seen during retained pilot')


if __name__ == '__main__':
    main()
