"""The steps of teaching a TWire, each reading and writing files in one work directory, and run(), which does
them all and writes one JSON report.

    generate   spec -> data.json            problems of every split, with twins
    discover   data.json -> data.json       verified traces; discover.json says what was dropped and why
    check      data.json -> gates.json      the data-quality gates; a failure stops here
    base       -> base-seed<n>-<key>.npz    the existing model (trained once per seed, reader, circuits and
                                            TWire set; reused only while all of these are the same)
    finetune   base.npz, data.json -> model.npz
    evaluate   model.npz -> evaluate.json   closed loop, before and after; the evaluation gates
    curve      -> curve.json                solved share against the number of new examples, with ablations
    bench-add  data.json -> benchmarks/teach/

The work directory holds bulk data and models; it is not committed (runs/ is in .gitignore).
"""
import importlib
import json
import os
import time

from ..model import Model
from . import bench, data as D, spec as S, train as T

COUNTS = {'train': 600, 'test_numbers': 150, 'test_words': 150, 'test_wording': 150, 'probe': 100}
SIZES = (10, 20, 50, 100, 200, 500)
# Evaluation gates: closed-loop solved share in percent on held-out
# problems of the train templates (other numbers; other words), for problems that need the TWire and for
# contrast problems; and the most the old families may lose. Held-out wording is reported, not gated: M0 gives
# an unseen word no weight, so it measures how far the features that remain carry, not the data. Probes are
# reported, not gated: they are written to find what the model learned instead of the wording.
# The share of contrast runs that call the TWire is gated apart from contrast solved: a contrast can fail for
# a reason that has nothing to do with the TWire.
EVAL_GATES = tuple((split, measure, op, need) for split in ('test_numbers', 'test_words')
                   for measure, op, need in (('use', '>=', 90.0), ('contrast', '>=', 90.0), ('contrast_called', '<=', 5.0)))
MAX_OLD_DROP = 2.0


def _path(work, name):
    return os.path.join(work, name)


def _save(work, name, obj):
    os.makedirs(work, exist_ok=True)
    with open(_path(work, name), 'w', encoding='utf-8') as fh:
        json.dump(obj, fh, indent=1 if name == 'data.json' else 2)
        fh.write('\n')


def _load(work, name):
    with open(_path(work, name), encoding='utf-8') as fh:
        return json.load(fh)


def load_spec(path):
    spec = S.load(path)
    importlib.import_module(spec.plugin)
    return spec


def spec_of(work):
    return load_spec(_load(work, 'state.json')['spec'])


def generate(spec_path, work, seed, counts=None):
    spec = load_spec(spec_path)
    counts = dict(COUNTS, **(counts or {}))
    data = S.generate(spec, counts, seed)
    _save(work, 'state.json', {'spec': os.path.abspath(spec_path), 'seed': seed, 'counts': counts})
    _save(work, 'data.json', data)
    return {split: len(ps) for split, ps in data.items()}


def discover(work):
    spec, seed = spec_of(work), _load(work, 'state.json')['seed']
    data = _load(work, 'data.json')
    report = D.discover(spec, data, seed)
    _save(work, 'data.json', data)
    _save(work, 'discover.json', report)
    return report


def check(work):
    spec = spec_of(work)
    gates, info = D.check(spec, _load(work, 'data.json'))
    _save(work, 'gates.json', {'gates': gates, 'info': info})
    D.stop_on_failure(gates)
    return gates, info


def base_key(seed):
    """What the base model depends on: the seed, the reader, the circuits of its training problems, and the
    TWires it knows. A base model trained under another key is trained again, never reused."""
    import hashlib
    from .. import reading
    from ..twires import TWIRES
    old, _ = T.old_problems(seed)
    h = hashlib.sha256()
    for part in ['model: wirevm.model', reading.reader_name(), ' '.join(sorted(TWIRES))] + [p['sop'] or '' for p in old]:
        h.update(part.encode() + b'\0')
    return h.hexdigest()[:16]


def base(work, seed):
    """The existing model, trained once per key (base_key) and reused."""
    path = _path(work, f'base-seed{seed}-{base_key(seed)}.npz')
    if not os.path.exists(path):
        os.makedirs(work, exist_ok=True)
        T.base(seed, path)
    return path


def kept_train(data, contrast=True):
    return [p for p in data['train'] if 'trace' in p and (contrast or p['use'])]


def finetune(work, n=None, replay=1.0, contrast=True):
    spec, seed = spec_of(work), _load(work, 'state.json')['seed']
    data = _load(work, 'data.json')
    new = kept_train(data, contrast)[:n]
    old, _ = T.old_problems(seed)
    policy, info = T.finetune(base(work, seed), spec.twire, new, old, seed, replay)
    policy.save(_path(work, 'model.npz'))
    _save(work, 'finetune.json', info)
    return info


def evaluate(work):
    spec = spec_of(work)
    seed = _load(work, 'state.json')['seed']
    data = _load(work, 'data.json')
    _, old_test = T.old_problems(seed)
    before = T.evaluate(Model.load(base(work, seed)), data, old_test, spec.twire)
    after = T.evaluate(Model.load(_path(work, 'model.npz')), data, old_test, spec.twire, by_template=True)
    gates = [D._gate(f'{split}_{measure}' + ('_solved' if measure in ('use', 'contrast') else ''),
                     after[split][measure], op, need,
                     'too few examples, or the data teaches something else, or the model cannot see what decides '
                     'the answer: read the failures (python3 -m wirevm.teach show --split ...) and the skill\'s '
                     '"When a gate fails"') for split, measure, op, need in EVAL_GATES]
    gates.append(D._gate('old_families_lost_points', round(before['old_families'] - after['old_families'], 1), '<=',
                         MAX_OLD_DROP, 'old skills were lost: fine-tune with replay (--replay 1) or more of it'))
    report = {'before': before, 'after': after, 'gates': gates}
    _save(work, 'evaluate.json', report)
    D.stop_on_failure(gates)
    return report


def curve(spec_path, work, seeds=(1, 2), sizes=SIZES, counts=None, log=print):
    """Solved share against the number of new training problems, per seed, for: full (contrast problems among
    the new ones, replay of old ones 1:1), no_replay, and no_contrast (only problems that use the TWire)."""
    out = {'sizes': list(sizes), 'replay_ratio': 1.0, 'seeds': {}}
    for seed in seeds:
        w = os.path.join(work, f'curve-seed{seed}')
        generate(spec_path, w, seed, counts)
        discover(w)
        data = _load(w, 'data.json')
        spec = spec_of(w)
        old, old_test = T.old_problems(seed)
        path = base(work, seed)
        rows = {'base_model': T.evaluate(Model.load(path), data, old_test, spec.twire)}
        for variant, replay, contrast in (('full', 1.0, True), ('no_replay', 0.0, True), ('no_contrast', 1.0, False)):
            rows[variant] = {}
            pool = kept_train(data, contrast)
            for n in sizes:
                if n > len(pool):
                    continue
                policy, info = T.finetune(path, spec.twire, pool[:n], old, seed, replay)
                rows[variant][str(n)] = dict(T.evaluate(policy, data, old_test, spec.twire), steps=info['new_steps'])
                log(f"seed {seed} {variant:11s} n={n:4d}  " + '  '.join(
                    f"{k} {v['use']}/{v['contrast']}" for k, v in rows[variant][str(n)].items() if isinstance(v, dict))
                    + f"  old {rows[variant][str(n)]['old_families']}")
        out['seeds'][str(seed)] = rows
    _save(work, 'curve.json', out)
    return out


def bench_add(work, per_split=8, root=bench.ROOT):
    spec, seed = spec_of(work), _load(work, 'state.json')['seed']
    return bench.add(spec, _load(work, 'data.json'), seed, per_split, root)


def run(spec_path, work, seed=1, report_path=None, counts=None, curve_seeds=(1, 2), sizes=SIZES, add_to_bench=True,
        bench_root=bench.ROOT, log=print):
    """Every step; stops at the first failing gate. The report is written in either case."""
    report = {'spec': os.path.relpath(os.path.abspath(spec_path)), 'seed': seed, 'seconds': {}}
    t = start = time.time()

    def lap(name):
        nonlocal t
        report['seconds'][name] = round(time.time() - t, 1)
        t = time.time()
    try:
        spec = load_spec(spec_path)
        report['twire'] = spec.twire
        report['spec_sha256'] = bench.sha256(spec_path)
        report['generated'] = generate(spec_path, work, seed, counts)
        lap('generate')
        report['discover'] = discover(work)
        lap('discover')
        log(f"discover: {json.dumps({k: (v['kept'], v['problems']) for k, v in report['discover'].items()})}")
        try:
            report['gates'], report['data'] = check(work)
        except D.GateFailed:
            report['gates'] = _load(work, 'gates.json')['gates']
            raise
        lap('check')
        base(work, seed)
        lap('base')
        report['finetune'] = finetune(work)
        lap('finetune')
        try:
            report['evaluate'] = evaluate(work)
        except D.GateFailed:
            report['evaluate'] = _load(work, 'evaluate.json')
            raise
        lap('evaluate')
        if curve_seeds:
            report['curve'] = curve(spec_path, work, curve_seeds, sizes, counts, log)
            lap('curve')
        if add_to_bench:
            report['bench'] = bench_add(work, root=bench_root)
            lap('bench_add')
        report['result'] = 'passed'
    except (D.GateFailed, S.SpecError, bench.Refused) as e:
        report['result'] = 'stopped'
        report['why'] = str(e).split('\n')
        log('STOPPED\n' + str(e))
    report['seconds']['total'] = round(time.time() - start, 1)
    if report_path:
        os.makedirs(os.path.dirname(os.path.abspath(report_path)), exist_ok=True)
        with open(report_path, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, indent=2)
            fh.write('\n')
    return report


def failures(work, split='test_wording', limit=10):
    """Held-out problems the fine-tuned model gets wrong: text, the answer, what it answered, the calls it made."""
    spec_of(work)
    data = _load(work, 'data.json')
    policy = Model.load(_path(work, 'model.npz'))
    out = []
    for p in data.get(split, []):
        vm = D.machine(p['sop'])
        got = policy.solve(vm)
        if not D.search.same_answer(got, p['answer']):
            out.append({'template': p['template'], 'text': p['text'], 'answer': p['answer'], 'got': got,
                        'calls': [str(c) for c in vm.trace]})
            if len(out) == limit:
                break
    return out
