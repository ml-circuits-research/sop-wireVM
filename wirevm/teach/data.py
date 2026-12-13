"""Traces for generated problems, and the gates on the data, before any training.

discover() runs the existing search (wirevm/search.py) on every problem: all functionally distinct traces of
at most max_ops operations that reach the spec's answer, then only those that also give every twin's answer
on the twin's numbers. A problem is kept only when exactly one cheapest trace is left and that trace, compiled
to calls, replays on a fresh machine to the answer and on every twin's machine to the twin's answer. Every
dropped problem is counted with its reason.

check() computes the data-quality gates. Each is a number with a threshold; a failing gate stops the pipeline
(GateFailed) with what to look at.
"""
import random
import re
from collections import Counter

from .. import VM, search, toy
from ..kb import MemoryKB
from .spec import held_out_items

CORE = ('tool.add', 'tool.sub', 'tool.mul', 'tool.div')
KB = MemoryKB(toy.KB)


class GateFailed(Exception):
    pass


def machine(sop):
    vm = VM(kb=KB)
    vm.load(sop)
    return vm


def calls_from_json(calls):
    return [(name, {k: tuple(v) if isinstance(v, list) else v for k, v in params.items()}) for name, params in calls]


def replays(sop, calls, answer):
    """Does a fresh machine, given these calls, halt with this answer? Returns (ok, machine)."""
    vm = machine(sop)
    try:
        search.replay(vm, calls_from_json(calls))
    except Exception:
        return False, vm
    return vm.halted and search.same_answer(vm.answer, answer), vm


ROLE_USE = 'the twins do not rule out a trace without the TWire'
ROLE_CONTRAST = 'a contrast problem\'s cheapest trace uses the TWire'


def mentions(expr, twire):
    return expr[0] != 'leaf' and (expr[0] == twire or mentions(expr[1], twire) or mentions(expr[2], twire))


def discover_one(p, ops, max_ops, rng, twire):
    """The verified trace of one problem, or the reason there is none. Fills p['trace'] or p['dropped'].
    The spec says whether the problem needs the TWire; a problem whose cheapest trace says otherwise is
    dropped, not kept: its twins could not tell the two readings apart, or its template is wrong (the gates
    count both)."""
    vm = machine(p['sop'])
    leaves = search.leaves_of(vm, rng)
    twins = []
    for t in p['twins']:
        tvm = machine(t['sop'])
        twins.append(([tvm.value(wire) if wire in tvm.wmem else v for wire, v, _, _ in leaves], t['answer']))
    # search.discover builds traces of at least one operation; a trace that halts on a number already there
    # (the question names it, or the TWire's answer is one of its arguments on this instance) costs nothing
    # and must compete too, or a contrast "How many does Ben have?" would get a needless call
    hits = [(1 if about else 0, fp, ('leaf', i)) for i, (_, v, fp, about) in enumerate(leaves)
            if search.close(v, p['answer'])]
    hits += search.discover(leaves, p['answer'], max_ops, ops)
    hits.sort(key=lambda h: h[0])
    fit = [h for h in hits if search.fits(h[2], twins)]
    # a shortcut: another function, no more expensive than the kept one, that reaches the answer on this
    # instance; without twins the search could have picked it
    p['hits'] = {'reach_the_answer': len(hits), 'fit_the_twins': len(fit),
                 'shortcut': bool(fit) and any(h[0] <= fit[0][0] and h[1] != fit[0][1] for h in hits)}
    if not hits:
        p['dropped'] = 'no trace of at most max_ops operations reaches the answer'
        return p
    if not fit:
        p['dropped'] = 'traces reach the answer, none gives the twins\' answers'
        return p
    tied = [h for h in fit if h[0] == fit[0][0]]
    if len(tied) > 1:
        p['dropped'] = 'the twins leave several cheapest traces'
        return p
    if mentions(tied[0][2], twire) != p['use']:
        p['dropped'] = ROLE_USE if p['use'] else ROLE_CONTRAST
        return p
    calls = search.compile_trace(tied[0][2], leaves, {i: n for n, i in enumerate(vm.wmem)})
    calls = [[name, {k: list(v) if isinstance(v, tuple) else v for k, v in params.items()}] for name, params in calls]
    ok, done = replays(p['sop'], calls, p['answer'])
    if not ok:
        p['dropped'] = 'the trace does not replay to the answer'
        return p
    if not all(replays(t['sop'], calls, t['answer'])[0] for t in p['twins']):
        p['dropped'] = 'the trace does not replay to a twin\'s answer'
        return p
    p['trace'] = calls
    p['trace_sop'] = '\n'.join(str(c) for c in done.trace)
    return p


def discover(spec, data, seed):
    """Traces for every problem of every split, in place. Returns {split: {kept, dropped: {reason: n}}}."""
    from ..twires import TWIRES
    ops = search.computing(CORE + (spec.twire,))
    if spec.twire not in TWIRES:
        raise GateFailed(f'{spec.twire} is not registered: load its plugin ({spec.plugin}) first')
    rng = random.Random(f'discover:{seed}')
    report = {}
    for split, problems in data.items():
        if split == 'probe':                         # answered in closed loop only; no twins, no trace
            continue
        for p in problems:
            if not p['read']:
                p['dropped'], p['hits'] = 'not read by soplang-nlu', {'shortcut': 0}
                continue
            discover_one(p, ops, spec.max_ops, rng, spec.twire)
        kept = sum('trace' in p for p in problems)
        report[split] = {'problems': len(problems), 'kept': kept,
                         'dropped': dict(Counter(p['dropped'] for p in problems if 'dropped' in p)),
                         'dropped_by_template': dict(Counter(p['template'] for p in problems if 'dropped' in p)),
                         'shortcuts_the_twins_removed': sum(p['hits']['shortcut'] for p in problems)}
    return report


# ---- gates ----------------------------------------------------------------------------------------------------
def uses(p, twire):
    return any(name == twire for name, _ in p['trace'])


def _gate(name, value, op, threshold, hint):
    ok = {'>=': value >= threshold, '<=': value <= threshold, '==': value == threshold}[op]
    return {'gate': name, 'value': value, 'needs': f'{op} {threshold}', 'pass': bool(ok), 'if_it_fails': hint}


def check(spec, data):
    """The data-quality gates, as a list of {gate, value, needs, pass, if_it_fails}."""
    tw = spec.twire
    train = data['train']
    kept = [p for p in train if 'trace' in p]
    every = [p for ps in data.values() for p in ps]
    every_kept = [p for p in every if 'trace' in p]
    gates = []
    seeds = [p for p in train if 'seed_wire' in p]
    gates.append(_gate('seeds_agree', sum(p['text'] == p['seed_text'] and abs(p['answer'] - p['seed_answer']) < 1e-9
                                          for p in seeds) / max(len(seeds), 1), '==', 1.0,
                       'a seed\'s written text or hand answer differs from what its template and formula give: '
                       'fix the template, the formula or the seed (report: seeds)'))
    gates.append(_gate('seeds_traced', sum('trace' in p for p in seeds) / max(len(seeds), 1), '==', 1.0,
                       'the search found no verified trace for a seed: the TWire, max_ops or the twin rule is wrong'))
    gates.append(_gate('seeds_written', len(seeds), '>=', 3, 'write at least three seeds by hand'))
    gates.append(_gate('read_by_soplang_nlu', sum(p['read'] for p in every) / max(len(every), 1), '>=', 0.95,
                       'soplang-nlu gives no valid circuit for many texts: reword the sentences it cannot read '
                       '(report: discover, dropped_by_template)'))
    texts = Counter(p['text'] for p in every)
    gates.append(_gate('duplicate_texts', sum(n - 1 for n in texts.values()), '==', 0,
                       'widen the number ranges or add words'))
    held = held_out_items(spec)
    leaked = sum(bool(held & set(re.findall(r"[\w']+", p['text']))) for p in train)
    gates.append(_gate('held_out_words_in_train', leaked, '==', 0, 'a test= item is also a training item or a fixed word'))
    wording = [p for p in data.get('test_wording', []) if p['use']]
    gates.append(_gate('held_out_wording_problems', len(wording), '>=', 1,
                       'add a template with use=true split=test: a wording never trained on'))
    gates.append(_gate('traces_kept', round(len(kept) / max(len(train), 1), 4), '>=', 0.95,
                       'see discover.dropped: no trace means the formula is not reachable in max_ops steps of '
                       'the core TWires and this one; several cheapest traces mean the twin rule varies too little'))
    replayed = sum(replays(p['sop'], p['trace'], p['answer'])[0]
                   and all(replays(t['sop'], p['trace'], t['answer'])[0] for t in p['twins']) for p in every_kept)
    gates.append(_gate('kept_traces_replay', replayed / max(len(every_kept), 1), '==', 1.0,
                       'a kept trace no longer replays: the TWire\'s code changed since discover; run discover again'))
    use, contrast = [p for p in kept if p['use']], [p for p in kept if not p['use']]
    use_all, contrast_all = [p for p in train if p['use']], [p for p in train if not p['use']]
    gates.append(_gate('use_problems_solvable_without_the_twire',
                       round(sum(p.get('dropped') == ROLE_USE for p in use_all) / max(len(use_all), 1), 4), '<=', 0.05,
                       'for many problems a trace without the TWire gives every twin\'s answer: the formula does not '
                       'need the TWire, or the ranges let one number decide (for max: make each number the larger '
                       'about half the time)'))
    gates.append(_gate('contrast_problems_solvable_with_the_twire',
                       round(sum(p.get('dropped') == ROLE_CONTRAST for p in contrast_all) / max(len(contrast_all), 1), 4),
                       '<=', 0.05, 'a contrast template is, on many instances, a problem for the TWire: make its '
                       'answer differ from what the TWire gives (a require that excludes those numbers)'))
    gates.append(_gate('twire_in_kept_use_traces', round(sum(uses(p, tw) for p in use) / max(len(use), 1), 4), '==', 1.0,
                       'a bug in wirevm/teach: a kept trace contradicts its template'))
    gates.append(_gate('twire_in_kept_contrast_traces', sum(uses(p, tw) for p in contrast), '==', 0,
                       'a bug in wirevm/teach: a kept trace contradicts its template'))
    share = len(contrast) / max(len(kept), 1)
    gates.append(_gate('contrast_share_off_by', round(abs(share - spec.contrast), 4), '<=', 0.1,
                       'many contrast problems were dropped, or there are no contrast templates'))
    templates = Counter(p['template'] for p in kept)
    n_templates = len([t for t in spec.templates if t.split == 'train'])
    gates.append(_gate('smallest_template_share', round(min(templates.values()) / max(len(kept), 1), 4)
                       if len(templates) == n_templates else 0.0, '>=', round(0.5 / n_templates, 4),
                       'a train template has (almost) no kept problems: see discover.dropped by template'))
    calls = [(p, params) for p in use for name, params in calls_from_json(p['trace']) if name == tw]
    gates.append(_gate('twire_calls_in_train', len(calls), '>=', 10, 'too few training problems use the TWire'))

    def source(p, ref):
        if isinstance(ref, tuple):
            return 'computed'
        vm = machine(p['sop'])
        return f'number {[w.id for w in vm.numbers()].index(ref) + 1} of the text' if ref.startswith('q') else 'kb'
    patterns = Counter(tuple(source(p, params[k]) for k in sorted(params)) for p, params in calls)
    gates.append(_gate('top_argument_pattern_share', round(patterns.most_common(1)[0][1] / max(len(calls), 1), 4)
                       if calls else 1.0, '<=', 0.8,
                       'the TWire is nearly always called on the same positions: add templates or distractors '
                       'that move its arguments (report: argument_patterns)'))
    values = []
    for p, params in calls:
        done = replays(p['sop'], p['trace'], p['answer'])[1]
        call = next(c for c in done.trace if c.type == tw)
        values.append(tuple(done.value(call.get(k)) for k in sorted(params)))
    per_param = [len({v[i] for v in values}) for i in range(len(values[0]))] if values else [0]
    gates.append(_gate('fewest_distinct_values_of_a_parameter', min(per_param), '>=', 5,
                       'a parameter takes almost always the same value: widen its number range'))
    gates.append(_gate('top_value_pair_share', round(Counter(values).most_common(1)[0][1] / max(len(values), 1), 4)
                       if values else 1.0, '<=', 0.1, 'the same arguments recur: widen the number ranges'))
    at = Counter()
    for p in kept:
        nums = [w for w in machine(p['sop']).numbers()]
        where = [i for i, w in enumerate(nums) if abs(float(w.get('value')) - p['answer']) < 1e-9]
        if where:
            at[where[0]] += 1
    top = at.most_common(1)[0][1] / sum(at.values()) if sum(at.values()) >= 10 else 0.0
    gates.append(_gate('answer_at_one_position_share', round(top, 4), '<=', 0.75,
                       'the answer is mostly the number at one position of the text: the model could learn to halt '
                       'there. Vary the order of the numbers (a template with the other order, or twins that swap)'))
    return gates, {'argument_patterns': {' / '.join(k): n for k, n in patterns.most_common()},
                   'answer_positions': dict(at), 'templates_kept': dict(templates)}


def stop_on_failure(gates):
    failed = [g for g in gates if not g['pass']]
    if failed:
        lines = [f"gate {g['gate']} = {g['value']}, needs {g['needs']}: {g['if_it_fails']}" for g in failed]
        raise GateFailed('\n'.join(lines))
