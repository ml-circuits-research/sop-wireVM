"""Fit two combined toolVSS selectors differing only in the training targets.

Run from sop-wireVM at fcdbc2e9 with the E37 archive and pinned rVSS release:
    source experiments/effects/env.sh
    python -B -m experiments.labyrinth_vss.train_toolvss_echo --out-dir ../external-data/wirevm/echo-01
Set CUDA_VISIBLE_DEVICES=0 after sourcing to opt into GPU training. A fresh
external directory is mandatory. Existing reader files are copied, never edited.
The paired score is exploratory on previously examined development/test data.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
ARMS = ('combined', 'echo')
SPLITS = ('dev', 'test')


def save(path, data):
    with path.open('x', encoding='utf8') as f:
        json.dump(data, f, indent=2, sort_keys=True, allow_nan=False)
        f.write('\n')


def setup(out):
    if not __debug__:
        raise RuntimeError('Upstream corpus checks require assertions. Disable Python optimization.')
    if ROOT != Path.cwd() or ROOT == out or ROOT in out.parents:
        raise ValueError('Run at repo root, with a fresh --out-dir outside the checkout.')
    if 'wirevm.reading' in sys.modules or 'automatic' in sys.modules:
        raise RuntimeError('Use a fresh Python process to isolate all cache paths.')
    old = Path(os.environ.get('WIREVM_CACHE', '../external-data/wirevm/effects/cache'))
    out.mkdir(parents=True, exist_ok=False)
    cache = out / 'cache'
    cache.mkdir()
    os.environ.update(A=str(out), EFFECT_REPORT=str(out), WIREVM_CACHE=str(cache),
                      WIREVM_READER='rvss')
    sys.path[:0] = [str(ROOT / 'experiments' / k) for k in
                    ('effects', 'e82_destinations', 'transport', 'discourse')]
    import automatic as a
    if a.PATH.resolve() != out or a.REPORT.resolve() != out:
        raise RuntimeError('Unexpected upstream output path.')
    manifest = json.loads((ROOT / 'experiments/discourse/source.json').read_bytes())
    name = manifest['reader'] + '.jsonl'
    if (old / name).is_file():
        shutil.copyfile(old / name, cache / name)
    return a


def warm_cache():
    """Materialize just input readings. streams.read will check all frozen digests."""
    from source import files, text, verify
    from wirevm.reading import Readings
    verify()
    reader = Readings('rvss')
    ref = json.loads((ROOT / 'experiments/discourse/source.json').read_bytes())
    if reader.cache_key != ref['reader']:
        raise ValueError('Expected pinned rVSS release ' + ref['reader'])
    jobs = max(1, int(os.environ.get('JOBS', '4')))
    words = set()
    for _, name, rows in files(('train', 'dev', 'test')):
        if name == 'schema.json':
            words.update(' '.join(k['description'].split()) for s in rows
                         for k in s['slots'] + s['intents'])
        else:
            words.update(text(t) for d in rows for t in d['turns'] if t['speaker'] == 'USER')
    missing = sorted(words.difference(reader.known))
    for i in range(0, len(missing), 500 * jobs):
        print('Reading inputs', i, '/', len(missing), flush=True)
        reader.read(missing[i:i + 500 * jobs], jobs=jobs, chunk=500)


def targets(a, data, replies, shape):
    from wirevm.tools.labyrinth.weak_labels import BooleanTeacher
    teacher = BooleanTeacher(data['schema'])
    # Echo needs only public anchor frequencies and a repeated term.
    # No polarity votes or label from a conversation are used on any other row.
    y = {arm: a.np.zeros(shape, a.np.float32) for arm in ARMS}
    for i, r in enumerate(data['rows']):
        o = r['obs']
        axes = data['schema'][o['service']]
        reply = replies[a.key(r)]
        base = a.new_coordinates(o, axes, reply)
        added = teacher.propose(o, reply)['echo']
        if not set(base) <= added <= set(axes):
            raise ValueError('Invalid echo supervision.')
        for arm, signal in zip(ARMS, (base, added), strict=True):
            y[arm][i, :len(axes)] = [k in signal for k in axes]
    return y


def train(a):
    data, replies, syntax = a.read('train')
    rows = data['rows']
    terms = Counter()
    for r in rows:
        terms.update(sorted(a.tokens(syntax[r['obs']['utterance']])[0]))
    vocab = tuple(k for k, _ in terms.most_common(80))
    profiles = [a.orient(data, replies, syntax, side) for side in range(2)]
    shared = a.batch(data, syntax, profiles, vocab)
    y = targets(a, data, replies, tuple(shared[2].shape))
    ref = json.loads((a.ROOT / 'automatic-fit.json').read_bytes())
    protocol = a.sha((a.ROOT / 'automatic.md').read_bytes())
    if protocol != ref['protocol'] or a.sha(y['combined'].tobytes()) != ref['signals_sha256']:
        raise ValueError('Base targets or protocol differ from frozen automatic fit.')
    report = dict(protocol=protocol, train=len(rows), device=a.DEVICE, seed=a.SEED,
                  paired_change='Only the original combined training mask vs BooleanTeacher.echo',
                  epochs=12, batch_size=256, updates_per_arm=12*((len(rows)+255)//256),
                  examples_changed=int((y['echo'] != y['combined']).any(axis=1).sum()),
                  script_sha256=a.sha(Path(__file__).read_bytes()),
                  torch_version=str(a.torch.__version__), numpy_version=str(a.np.__version__))
    for arm in ARMS:
        # fit re-seeds the network, dropout and permutation generator. Both
        # names take exactly the upstream combined architecture and features.
        fit = a.fit(arm, shared, a.tensor(y[arm]), vocab)
        report[arm] = dict(fit, signals_sha256=a.sha(y[arm].tobytes()),
                           positives=int(y[arm].sum()), active=int(y[arm].any(axis=1).sum()))
    if any(report['combined'][k] != report['echo'][k] for k in ('start', 'parameters')):
        raise RuntimeError('Paired initialization failed.')
    report['same_baseline_checkpoint_bytes_as_upstream'] = (
        ref['combined']['sha256'] == report['combined']['sha256'])
    save(a.PATH / 'automatic-fit.json', report)


def freeze(a, split):
    data, replies, syntax = a.read(split)
    profiles = [a.orient(data, replies, syntax, 0)]
    data['rows'] = [r for r in data['rows'] if a.half(r)]
    keys = list(map(a.key, data['rows']))
    if set(keys).intersection(replies):
        raise ValueError('Future reply reached a scored observation.')
    predictions = {}
    for arm in ARMS:
        if not (a.PATH / (arm + '.npz')).is_file():
            raise FileNotFoundError(arm)
        vocab, net = a.load(arm)
        if arm == 'combined':
            initial = vocab
            shared = a.batch(data, syntax, profiles, vocab)
        elif vocab != initial:
            raise RuntimeError('Vocabulary mismatch.')
        predictions[arm] = a.infer(arm, net, shared, data)
    dest = a.PATH / (split + '-predictions.json')
    save(dest, dict(keys=keys, predictions=predictions))
    return dict(sha256=a.sha(dest.read_bytes()), count=len(keys), support=len(replies))


def score(a, split, frozen):
    # Evaluation-only imports. Never call upstream measure() or publish().
    from score_automatic import reference, automatic_report
    from measure import parent, assess
    from wirevm.tools.dialogue import assertion
    from wirevm.tools.effects import EffectIndex, ResultSession, lookup
    data, _, syntax = a.read(split)
    rows = [r for r in data['rows'] if a.half(r)]
    seen, refs = reference(split)
    if [list(a.key(r)) for r in rows] != frozen['keys'] or set(map(a.key, rows)) != set(refs):
        raise ValueError('Frozen population mismatch.')
    pred = frozen['predictions']
    indices = {s: EffectIndex(spec) for s, spec in data['schema'].items()}
    surfaces = set()
    for i, r in enumerate(rows):
        o = r['obs']
        for arm in ARMS:
            values = lookup(indices[o['service']].axes, o['rows'], o['visible'], pred[arm][i])
            surfaces.update(map(assertion, values.values()))
    bot = parent()
    bot.reader.read(sorted(surfaces), jobs=max(1, int(os.getenv('JOBS','4'))), chunk=100)
    session = ResultSession(bot, None, None, None)
    ledger = []
    for i, r in enumerate(rows):
        o, gold = r['obs'], refs[a.key(r)]
        session.index = indices[o['service']]
        session.attach(o['rows'], o['visible'])
        row = dict(dialogue=r['dialogue'], turn=r['turn'], count=len(gold),
                   new=int(o['service'] not in seen), missing=int(None in gold.values()))
        for arm in ARMS:
            row.update(assess(session, syntax[o['utterance']], arm, pred[arm][i], gold))
        ledger.append(row)
    save(a.PATH / (split + '-ledger.json'), ledger)
    result = automatic_report(ledger, ARMS)
    save(a.PATH / (split + '-results.json'), result)
    print(split, result['requests'], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, required=True)
    out = parser.parse_args().out_dir.resolve()
    a = setup(out)
    warm_cache()
    train(a)
    manifest = {s: freeze(a, s) for s in SPLITS}
    save(out / 'frozen.json', manifest)
    checked = {}
    for s in SPLITS:
        raw = (out / (s + '-predictions.json')).read_bytes()
        if a.sha(raw) != manifest[s]['sha256']:
            raise ValueError('Predictions changed before scoring.')
        checked[s] = json.loads(raw)
        if set(checked[s]['predictions']) != set(ARMS):
            raise ValueError('Both arms are required before evaluation.')
    if not Path(os.getenv('EFFECT_PARENT', 'missing')).is_file():
        from experiments.e66_reactions.assemble_reactions import build
        bundle = out / 'e66-parent.zip'
        bundle.write_bytes(build('e63'))
        os.environ['EFFECT_PARENT'] = str(bundle)
    for s in SPLITS:
        score(a, s, checked[s])


if __name__ == '__main__':
    main()
