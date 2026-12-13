"""The existing model, fine-tuning it on a new TWire, and the closed-loop evaluation.

base()      trains model M0 (wirevm/policy.py) on reference traces of the micro-world's 13 families
            (wirevm/toy.py) and saves it: it stands for "the model that exists before the new TWire".
finetune()  loads that model, offers the new TWire (Featurizer.add: the old feature numbers, and with them the
            old weights, stay valid) and continues the same SGD on the new examples mixed with a replay sample
            of old examples, so that what the model knew is trained again beside what is new.
solved()    the model alone, in the loop on the machine, on problems it never saw: the share it answers right.

Fine-tuning M0 is honest continued training: the weights are loaded, not reset, and every old feature keeps
its number. What it is not: M0 has no shared representation of words, so a word first seen in the new
examples starts from weight zero; the new TWire's features are all new and start from zero too.
"""
import random

import numpy as np

from .. import search, toy
from ..policy import Featurizer, Policy
from .data import CORE, calls_from_json, machine

KB_WIRES = {'dozen': 'k.dozen', 'week': 'k.week', 'pair': 'k.pair'}


def old_problems(seed, n_train=600, n_test=400):
    """The micro-world as E1 draws it: n_train training problems (those whose text is also a test text left
    out) and n_test unseen ones, each training problem with its reference trace as calls."""
    data = toy.dataset(n_train + n_test, seed)
    train, test = data[:n_train], data[n_train:]
    texts = {p['text'] for p in test}
    train = [p for p in train if p['text'] not in texts]
    rng = random.Random(seed)
    for p in train:
        vm = machine(p['sop'])
        leaves = search.leaves_of(vm, rng)
        calls = search.compile_trace(search.gold_expression(p['program'], leaves, KB_WIRES), leaves,
                                     {i: n for n, i in enumerate(vm.wmem)})
        p['trace'] = [[name, {k: list(v) if isinstance(v, tuple) else v for k, v in params.items()}]
                      for name, params in calls]
    return train, test


def examples_of(featurizer, problems):
    """(feature matrix, index of the call taken) at every step of every trace. Returns (examples, problems
    whose trace the model's menu does not offer)."""
    out, missing = [], 0
    for p in problems:
        steps = []

        def on_step(vm, name, params):
            calls, M = featurizer.featurize(vm)
            steps.append((M, calls.index((name, params))))
        try:
            search.replay(machine(p['sop']), calls_from_json(p['trace']), on_step)
        except ValueError:
            missing += 1
            continue
        out += steps
    return out, missing


def base(seed, path=None):
    """The existing model: M0 trained on the micro-world's reference traces."""
    train, _ = old_problems(seed)
    policy = Policy(Featurizer(ops=CORE), seed)
    examples, _ = examples_of(policy.f, train)
    policy.fit(examples)
    if path:
        policy.save(path)
    return policy


def finetune(base_path, twire, new, old, seed, replay=1.0):
    """Continue training the saved model on the new problems, with round(replay * len(new)) old problems
    drawn at random beside them. Returns (policy, info)."""
    policy = Policy.load(base_path)
    policy.f.add(twire)
    policy.rng = np.random.default_rng(seed)
    k = min(len(old), int(round(replay * len(new))))
    sample = random.Random(seed).sample(old, k) if k else []
    examples, missing = examples_of(policy.f, new)
    old_examples, _ = examples_of(policy.f, sample)
    policy.fit(examples + old_examples)
    return policy, {'new_problems': len(new), 'new_steps': len(examples), 'replay_problems': k,
                    'replay_steps': len(old_examples), 'new_traces_not_offered': missing}


def solved(policy, problems, twire=None):
    """Share of problems the model alone solves in closed loop, in percent. With twire: also the share of
    runs that called it ((solved, called))."""
    if not problems:
        return None if twire is None else (None, None)
    right, called = 0, 0
    for p in problems:
        vm = machine(p['sop'])
        right += search.same_answer(policy.solve(vm), p['answer'])
        called += any(c.type == twire for c in vm.trace)
    share = lambda k: round(100.0 * k / len(problems), 1)                       # noqa: E731
    return share(right) if twire is None else (share(right), share(called))


def evaluate(policy, data, old_test, twire, by_template=False):
    """Closed loop on each held-out split of the new TWire: for problems that need it (use) and for contrast
    problems, the share solved and the share of runs that called the TWire (use_called should be 100,
    contrast_called 0: a contrast can be failed for another reason than calling it). Then the old families:
    solved, and runs that called the new TWire. With by_template, solved per template."""
    out = {}
    for split in ('test_numbers', 'test_words', 'test_wording', 'probe'):
        ps = data.get(split, [])
        if not ps:
            continue
        use, use_called = solved(policy, [p for p in ps if p['use']], twire)
        contrast, contrast_called = solved(policy, [p for p in ps if not p['use']], twire)
        out[split] = {'use': use, 'contrast': contrast, 'use_called': use_called, 'contrast_called': contrast_called}
        if by_template:
            out[split]['by_template'] = {t: solved(policy, [p for p in ps if p['template'] == t])
                                         for t in sorted({p['template'] for p in ps})}
    out['old_families'], out['old_families_called'] = solved(policy, old_test, twire)
    return out
