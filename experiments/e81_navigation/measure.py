"""Fixed comparisons. Run in the repository root with the environment in README.md."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random
import tempfile
from time import perf_counter

import numpy as np
from wirevm import reading
from wirevm.tools import dialogue, toolvss
from wirevm.toolvss import ToolChat
from fit_map import CHECKPOINT, fit
from archive import records
from navigate import ARMS, begin, cache_levels, effect, explore, features, select
import panels

HERE = Path(__file__).resolve().parent
START = perf_counter()


def compare(samples):
    """Resample whole clusters. Preserve unequal cluster sizes in the denominator."""
    tab = np.array([[len(rows), *np.sum(rows, axis=0)] for rows in samples.values()])
    trial = tab.sum(axis=0)
    draws = []
    rng = np.random.default_rng(81001)
    for _ in range(100):
        draws.append(tab[rng.integers(len(tab), size=(100, len(tab)))].sum(axis=1))
    resampled = np.concatenate(draws)
    differences = {}
    for i in (2, 3):
        delta = (resampled[:, i+1] - resampled[:, 2]) / resampled[:, 0]
        differences[ARMS[i]] = dict(delta=(trial[i+1] - trial[2]) / trial[0],
                                    ci95=np.quantile(delta, [.025, .975]).tolist())
    return dict(n=int(trial[0]), correct=dict(zip(ARMS, map(int, trial[1:]), strict=True)),
                clusters=len(tab), over_complete=differences)


class Audit:
    def __init__(self, bot, projector):
        self.bot = bot
        self.projector = projector
        self.measured = Counter()
        self.scored = defaultdict(lambda: defaultdict(list))
        self.details = defaultdict(Counter)
        self.projection = defaultdict(Counter)
        self.writes = defaultdict(Counter)
        self.reasoning_errors = Counter()
        self.train_prompts = {r['prompt'] for r in records('memory')}

    def decide(self, root, supplied, blocked=()):
        rank = self.projector.preferences(features(self.bot.model, root))
        paths, count = explore(self.bot.model, root, blocked)
        self.measured.update(count)
        self.measured['graphs'] += 1
        chosen = select(paths, rank, supplied)
        return paths, rank, chosen

    def row(self, label, group, result, supplied, passes, exact=None):
        paths, rank, chosen = result
        ok = [bool(passes(vm)) for vm in chosen]
        self.scored[label][group].append(ok)
        for name, pref in zip(('vsa', 'local'), rank):
            self.projection[label][name] += int(max(pref, key=pref.get) == supplied)
        correct = [bool(passes(p.vm)) for p in paths]
        matches = [good for p, good in zip(paths, correct) if effect(p.vm) == supplied]
        detail = self.details[label]
        detail['any_correct'] += int(any(correct))
        detail['target_reachable'] += int(bool(matches))
        detail['target_multiple_paths'] += int(len(matches) > 1)
        detail['target_mixed'] += int(any(matches) and not all(matches))
        detail['target_correct_available'] += int(any(matches))
        detail['miss_within_target'] += int(any(matches) and not ok[-1])
        for arm, vm in zip(ARMS, chosen):
            detail[arm + '_empty'] += int(vm is None)
            if exact is not None:
                detail[arm + '_exact'] += int(panels.text(vm) == exact)
        return ok

    def finish(self):
        return dict(graphs=self.measured, results={k:compare(rows) for k,rows in self.scored.items()},
                    details=self.details, target_top1=self.projection)


def reasoning(audit, facts, known):
    target = ('inference', False)
    for family, group, context, query, expected in facts:
        vm = begin(audit.bot, panels.joined([known[t] for t in context + [query]]))
        result = audit.decide(vm, target)
        ok = audit.row('reason', group, result, target, lambda v: panels.valid_reason(v, expected))
        if not any(panels.valid_reason(path.vm, expected) for path in result[0]):
            oracle = result[2][-1]
            status = oracle.proof['reasoning']['status'] if oracle else 'missing'
            audit.reasoning_errors[status] += 1
        if family == 'join':
            audit.scored['join'][group].append(ok)
    rows = list(audit.scored['join'].values())
    assert len(rows) == 120 and all(len(r) == 2 for r in rows)
    for idx, pair in enumerate(rows):
        audit.scored['join_pair'][idx].append(np.all(pair, axis=0))


def social(audit, examples):
    for i, (_, sop, expected, group) in enumerate(examples):
        target = (group, False)
        result = audit.decide(begin(audit.bot, panels.joined([sop])), target)
        audit.row('follow' if group == 'follow' else 'social', i, result, target,
                  lambda v: panels.valid_social(v, expected, group), expected)


def catalog(audit, snapshot):
    rows = {f'k.{i}': row for i, row in enumerate(snapshot['catalog'])}
    keys = list(rows)
    random.Random(2001).shuffle(keys)
    keys = keys[-100:]
    fields = audit.bot.kb['fields']
    prompts = list(snapshot['query'])
    target = ('result', False)
    prompts = [snapshot['query'][p] for p in prompts]
    for i, key in enumerate(keys):
        other = next(k for k in keys[i+1:]+keys[:i] if all(rows[k][f] != rows[key][f] for f in fields))
        field, alternative = fields[i%2], fields[1-i%2]
        prompt = panels.joined([prompts[4*(i%2)+(i//2)%4]])
        triple = []
        for mode, visible, blocked in [
            ('visible', [(key, field)], ()),
            ('hidden', [(key, alternative)], ()),
            ('ambiguous', [(key, field), (other, field)], ()),
            ('no_reuse', [(key, field)], ('tool.reuse',)),
            ('no_lookup', [(key, alternative)], ('tool.lookup',)),
        ]:
            audit.bot.attach_results({k: rows[k] for k, _ in visible}, visible)
            vm = begin(audit.bot, prompt, entries=audit.bot.entries)
            result = audit.decide(vm, target, blocked)
            source = (key, field) if len(visible) == 1 else None
            wanted = rows[key][field]+'.' if source else snapshot['clarify']
            ok = audit.row(mode, key, result, target,
                           lambda v: panels.text(v) == wanted and v.proof.get('source') == source)
            if not blocked:
                triple.append(ok)
            if mode == 'no_lookup':
                for arm, v in zip(ARMS, result[2]):
                    # A factual catalog claim must name its source. Track the actual
                    # clarification separately from all generic off-task replies.
                    detail = audit.details[mode]
                    detail[arm+'_catalog_claim'] += int(bool(v and v.proof.get('source', ('',))[0] in rows))
                    detail[arm+'_clarified'] += int(panels.text(v) == snapshot['clarify'])
        audit.scored['catalog_triple'][key].append(np.all(triple, axis=0))
    audit.bot.reset()


def assignments(audit, split, facts, known):
    """Group equal histories for speed only. Commit the actual choice of each arm."""
    states = [({}, [])] * len(ARMS)
    targets = {}
    for i, (msg, _, (owner, field, value)) in enumerate(facts):
        writes = audit.writes[split + ('_initial' if i < 2 else '_later')]
        writes['n'] += 1
        writes['prompt_seen_in_memory_train'] += int(msg in audit.train_prompts)
        idx = 2*i
        sop = panels.joined([known[msg]])
        targets[owner, field] = (f'u{idx}.dialog.record', value+'.')
        memo = {}
        for n, (history, previous) in enumerate(states):
            key = id(history)
            if key not in memo:
                root = begin(audit.bot, sop, idx, history, previous)
                memo[key] = (history, audit.decide(root, ('confirm', True))[2], {})
            _, chosen, updates = memo[key]
            vm = chosen[n]
            if id(vm) not in updates:
                new = dict(history)
                if vm:
                    output = dialogue.commit(vm, new)
                else:
                    # Same behavior as ToolChat. A partial branch cannot commit its effects.
                    new.update((w.id, w) for w in dialogue.turn(sop, idx, 'user'))
                    output = None
                updates[id(vm)] = (new, [sop, output])
            states[n] = updates[id(vm)]
            record = states[n][0].get(f'u{idx}.dialog.record')
            if record:
                valid = (record.get('owner'), record.get('field'), record.get('content'),
                         record.get('source')) == (owner, field, value, f'u{idx}')
                writes[ARMS[n] + ('_valid' if valid else '_wrong')] += 1
            else:
                writes[ARMS[n] + '_absent'] += 1
    return states, targets


def memory(audit, split, cases, known):
    supplied = ('value', False)
    for i, (facts, questions) in enumerate(cases):
        states, targets = assignments(audit, split, facts, known)
        shared, own = [], []
        field = facts[0][2][1]
        for owner, (msg, expected, _) in zip(('user', 'assistant'), questions, strict=True):
            audit.writes[split + '_questions']['n'] += 1
            audit.writes[split + '_questions']['prompt_seen_in_memory_train'] += int(msg in audit.train_prompts)
            origin, wanted = targets[owner, field]
            assert expected == wanted
            sop = panels.joined([known[msg]])
            memo = {}
            chosen = []
            for n, (history, previous) in enumerate(states):
                if id(history) not in memo:
                    vm = begin(audit.bot, sop, 2*len(facts), history, previous)
                    memo[id(history)] = audit.decide(vm, supplied)
                chosen.append(memo[id(history)][2][n])
            def success(v):
                return panels.valid_recall(v, expected, origin, owner, field)
            shared.append(audit.row(split, i, memo[id(states[-1][0])], supplied, success))
            own.append([success(v) for v in chosen])
            audit.scored[split+'_own'][i].append(own[-1])
        audit.scored[split+'_pair'][i].append(np.all(shared, axis=0))
        audit.scored[split+'_own_pair'][i].append(np.all(own, axis=0))


def log(stage, audit):
    print(stage, 'seconds', round(perf_counter()-START, 1), 'graphs', audit.measured['graphs'], flush=True)


def run(reader):
    assert reader.cache_key == 'rvss-1494a483bc701735'
    assert sha256(CHECKPOINT.read_bytes()).hexdigest() == 'a783412f74722fc75053b04a0f1f08958ed6a6c1ea918816391bcd1124c7f5ec'
    projection, counts_ = fit(reader)
    facts, examples, sessions, known, snapshot, reason = panels.load(reader)
    bot = ToolChat(CHECKPOINT, reader=reader)
    cache_levels(bot.model)
    audit = Audit(bot, projection)
    log('ready', audit)
    reasoning(audit, facts, reason)
    log('reason', audit)
    social(audit, examples)
    log('social', audit)
    catalog(audit, snapshot)
    log('catalog', audit)
    for split, cases in zip(panels.SPLITS, sessions, strict=True):
        memory(audit, split, cases, known)
        log(split, audit)
    report = audit.finish()
    assert not audit.measured['truncated']
    report.update(effects=counts_, model=sha256(CHECKPOINT.read_bytes()).hexdigest(),
                  input=panels.EXPECTED, reader=reader.cache_key,
                  protocol=sha256((HERE/'protocol.md').read_bytes()).hexdigest())
    raw = json.dumps(report, sort_keys=True, indent=2)+'\n'
    output = HERE/'results.json'
    if output.exists() and raw != output.read_text():
        raise ValueError('result changed, investigate before replacing it')
    if not output.exists():
        output.write_text(raw)
    diagnostic = dict(writes=audit.writes, unreachable_by_status=audit.reasoning_errors,
                      primary_sha256=sha256(raw.encode()).hexdigest())
    (HERE/'diagnostic.json').write_text(json.dumps(diagnostic, sort_keys=True, indent=2)+'\n')
    for panel, row in report['results'].items():
        print(panel, row['n'], row['correct'])


if __name__ == '__main__':
    # Read any existing rVSS cache but keep additional reads in a private temporary directory.
    old = reading.LOCAL
    with tempfile.TemporaryDirectory(dir=HERE) as cache:
        # Initial reader loads the normal cache. Subsequent reader writes stay private.
        initial = reading.Readings('rvss')
        reading.LOCAL = cache
        try:
            run(initial)
        finally:
            reading.LOCAL = old
