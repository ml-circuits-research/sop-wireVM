"""Offline replay on held-out SODA modules. No future turns reach the planner.

Action and effect classes are programmatic labels. The effect panel scores the
next observed reaction conditional on the logged action, never a causal outcome
of an alternative reply. Text and timing stop before the external output reader.
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
from time import perf_counter_ns

from wirevm import corpus
from wirevm.tools.labyrinth import Policy, action, dialogs, effect
from wirevm.tools.labyrinth.state import fingerprint, norm


def surface(plan):
    return norm(' '.join(plan['sentences']))


def contains(text, value):
    return bool(value) and re.search(r'(?<!\w)' + re.escape(value) + r'(?!\w)', text) is not None


def ratio(n, d):
    return n / d if d else None


def score(distribution, actual):
    """Multiclass Brier in [0, 2]. A previously unseen label has probability zero."""
    if not math.isclose(sum(distribution.values()), 1., abs_tol=1e-6) or any(
            not 0 <= p <= 1 for p in distribution.values()):
        raise ValueError('expected a probability distribution')
    top = min(distribution, key=lambda x: (-distribution[x], x))
    return int(top == actual), sum((p - (k == actual))**2 for k, p in distribution.items()) + int(
        actual not in distribution)


def paired(rows):
    """Micro difference, sandwich SE clustered by whole conversation."""
    groups, n = len(rows), sum(den for _, den in rows)
    if not n:
        return dict(groups=0, n=0, delta=None, ci95=None)
    delta = sum(num for num, _ in rows) / n
    bounds = None
    if groups > 1:
        residual = sum((num - den * delta)**2 for num, den in rows)
        se = math.sqrt(groups / (groups - 1) * residual) / n
        bounds = [delta - 1.96 * se, delta + 1.96 * se]
    return dict(groups=groups, n=n, delta=delta, ci95=bounds)


def _scores(counts, names, n):
    return {name: dict(correct=counts[name], accuracy=ratio(counts[name], n),
                       brier=ratio(counts[name + '_loss'], n)) for name in names}


def record(counts, labels, actual):
    for name, distribution in labels.items():
        hit, loss = score(distribution, actual)
        counts[name] += hit
        counts[name + '_loss'] += loss


def _swap(history, i, kind, value, donor):
    """Only substitute whole observed turns with the same speaker and slot type."""
    for t in donor:
        if not t.readable or t.role != history[i].role or contains(norm(t.text), value):
            continue
        new = {norm(s.value) for s in t.slots if s.kind == kind and contains(norm(t.text), norm(s.value))}
        novel = {x for x in new if not any(contains(norm(old.text), x) for old in history)}
        if novel:
            return history[:i] + [t] + history[i+1:], novel
    return None, set()


def interventions(policy, history, plan, donor, probes):
    """Test the first uniquely sourced, rendered binding. No synthetic readings.

    Dropping a turn changes positions and may change the current utterance.
    A donor can change meaning. These are dependence probes, not graded answers.
    """
    out = surface(plan)
    for ref in plan['evidence']:
        i, value = ref['turn'], norm(ref['value'])
        if not isinstance(i, int) or not 0 <= i < len(history):
            continue
        slot = next((s for s in history[i].slots if norm(s.value) == value), None)
        if not slot or not contains(out, value) or not contains(norm(history[i].text), value):
            continue
        if any(contains(norm(t.text), value) for j, t in enumerate(history) if i != j):
            continue
        c = probes['current' if i == len(history) - 1 else 'earlier']
        c['eligible'] += 1
        if len(history) > 1:
            removed = surface(policy.plan(history[:i] + history[i+1:]))
            c['removed'] += 1
            c['removed_stale_text'] += int(contains(removed, value))
            c['removed_abstain'] += int(not removed)
        modified, novel = _swap(history, i, slot.kind, value, donor)
        if modified:
            alt = policy.plan(modified)
            text = surface(alt)
            c['swapped'] += 1
            c['swapped_stale_text'] += int(contains(text, value))
            c['swapped_abstain'] += int(not text)
            c['swapped_new_binding'] += int(any(
                r['turn'] == i and norm(r['value']) in novel and contains(text, norm(r['value']))
                for r in alt['evidence']))
        return


def _timing(samples):
    samples.sort()
    return dict(unit='ms', n=len(samples), mean=sum(samples)/len(samples),
                **{f'p{q}': samples[math.ceil(q * len(samples) / 100) - 1] for q in (50, 95, 99)})


def evaluate(policy, dialogues, *, events=None):
    """Streaming evaluation. Each input is (uid, ordered sequence of projected turns)."""
    totals, statuses, responses, labels = Counter(), Counter(), Counter(), Counter()
    outcomes, selected_labels = Counter(), Counter()
    clusters = defaultdict(list)
    probe_keys = ('eligible', 'removed', 'removed_stale_text', 'removed_abstain',
                  'swapped', 'swapped_stale_text', 'swapped_abstain', 'swapped_new_binding')
    probes = {k: Counter(dict.fromkeys(probe_keys, 0)) for k in ('current', 'earlier')}
    latency, donor = [], []
    uids, digests = set(), set()
    cohort = sha256()
    for uid, turns in dialogues:
        policy.check_split(uid, turns)
        digest = fingerprint(turns)
        if uid in uids or digest in digests:
            raise ValueError('duplicate evaluation dialogue')
        uids.add(uid)
        digests.add(digest)
        cohort.update(sha256(json.dumps([(t.role, norm(t.text)) for t in turns], ensure_ascii=False).encode()).digest())
        c = Counter()
        for i in range(1, len(turns)):
            if turns[i-1].role == turns[i].role:
                c['same_speaker'] += 1
                continue
            if not (turns[i-1].readable and turns[i].readable):
                c['unreadable_pair'] += 1
                continue
            # The policy sees only turns strictly preceding B, even in a long dialogue.
            history = turns[:i]
            start = perf_counter_ns()
            plan = policy.plan(history)
            latency.append((perf_counter_ns() - start) / 1e6)
            act_dist = policy.actions(history)
            last_dist = policy.actions(history[-1:]) if i > 1 else act_dist
            out = surface(plan)
            info = plan['explanation']
            selected = info.get('action') if out else None
            candidates = {norm(t) for t in info['reachable_texts']}
            moves = set(info['reachable_actions'])
            if out and (selected not in moves or out not in candidates):
                raise ValueError('proposal missing from the declared candidate set')
            interventions(policy, history, plan, donor, probes)
            observed = action(turns[i])
            record(c, dict(action_prior=policy.prior_actions, last=last_dist, history=act_dist), observed)
            labels[observed] += 1
            reference = norm(turns[i].text)
            cohort_name = 'seen' if policy.seen(reference) else 'unseen'
            c['observed_reachable'] += int(observed in moves)
            c['exact_reachable'] += int(reference in candidates)
            c[cohort_name + '_reachable'] += int(reference in candidates)
            c['empty_pool'] += int(not candidates)
            c['candidate_texts'] += len(candidates)
            c['n'] += 1
            c['planner_hit'] += int(selected == observed and bool(out))
            c['answered'] += int(bool(out))
            c['calls'] += len(plan['calls']) if not isinstance(plan['calls'], int) else plan['calls']
            c[cohort_name] += 1
            c[cohort_name + '_exact'] += int(out == reference and bool(out))
            statuses[plan['status']] += 1
            if out:
                selected_labels[selected] += 1
                responses[out] += 1
                c['bound'] += int(bool(plan['evidence']))
                c['unmatched_values'] += sum(
                    not (isinstance(r['turn'], int) and 0 <= r['turn'] < i and
                         contains(norm(history[r['turn']].text), norm(r['value'])) and
                         contains(out, norm(r['value']))) for r in plan['evidence'])
                c['values'] += len(plan['evidence'])
                digits = set(re.findall(r'\d+', out))
                if digits:
                    c['numeric_replies'] += 1
                    c['novel_digits'] += int(bool(digits - set(re.findall(
                        r'\d+', norm(' '.join(t.text for t in history))))))
            outcome = None
            # C must be the return of A. Ending a dialogue supplies no reaction label.
            returns = i+1 < len(turns) and turns[i+1].role == turns[i-1].role
            if returns and not turns[i+1].readable:
                c['unreadable_reaction'] += 1
            elif returns:
                predicted = policy.effects(history, observed)
                latest = policy.effects(history[-1:], observed) if i > 1 else predicted
                known = policy.by_action.get(observed)
                c['effect_fallback'] += int(not known)
                outcome = effect(turns[i-1], turns[i], turns[i+1])
                outcomes[outcome] += 1
                record(c, dict(effect_prior=policy.prior_effects, action_only=known or policy.prior_effects,
                               last_action=latest, history_action=predicted), outcome)
                c['aba'] += 1
            if events is not None:
                row = dict(uid=uid, turn=i, observed=observed, selected=selected, outcome=outcome,
                           status=plan['status'], text=out, reference_group=cohort_name,
                           action_reachable=observed in moves, exact_reachable=reference in candidates,
                           exact=bool(out) and out == reference, evidence=plan['evidence'])
                events.write(json.dumps(row, ensure_ascii=False) + '\n')
        if c['n']:
            for key, baseline in [('history', 'action_prior'), ('history', 'last'),
                                  ('planner_hit', 'action_prior')]:
                clusters[key + '_minus_' + baseline].append((c[key] - c[baseline], c['n']))
        if c['aba']:
            for baseline in ('action_only', 'last_action'):
                name = 'brier_history_action_minus_' + baseline
                clusters[name].append((c['history_action_loss'] - c[baseline + '_loss'], c['aba']))
        totals.update(c)
        donor = turns

    n, aba, emitted = totals['n'], totals['aba'], totals['answered']
    if not n:
        raise ValueError('no speaker changes available for replay')
    exact = totals['seen_exact'] + totals['unseen_exact']
    return dict(
        dialogues=len(uids), cohort_sha256=cohort.hexdigest(), pairs=n,
        skipped_same_speaker=totals['same_speaker'], recorded_ABA=aba,
        skipped_unreadable_pairs=totals['unreadable_pair'], skipped_unreadable_reactions=totals['unreadable_reaction'],
        action_labels=dict(labels), effect_labels=dict(outcomes), selected_labels=dict(selected_labels),
        action_forecast=_scores(totals, ('action_prior', 'last', 'history'), n),
        observed_effect_forecast=_scores(totals, ('effect_prior', 'action_only', 'last_action', 'history_action'), aba),
        effect_action_only_fallback=totals['effect_fallback'],
        paired_clustered={k: paired(v) for k, v in clusters.items()},
        constructibility=dict(
            empty_pools=totals['empty_pool'], mean_distinct_texts=totals['candidate_texts']/n,
            observed_action_n=totals['observed_reachable'], observed_action_rate=totals['observed_reachable']/n,
            exact_n=totals['exact_reachable'], exact_rate=totals['exact_reachable']/n,
            exact_unseen_n=totals['unseen_reachable'], exact_unseen_rate=ratio(totals['unseen_reachable'], totals['unseen']),
            selected_action_if_reachable=ratio(totals['planner_hit'], totals['observed_reachable']),
            selected_exact_if_reachable=ratio(exact, totals['exact_reachable'])),
        planner=dict(status=dict(statuses), answered=emitted, coverage=ratio(emitted, n),
                     action_correct=totals['planner_hit'], action_accuracy=ratio(totals['planner_hit'], n),
                     action_accuracy_if_emitted=ratio(totals['planner_hit'], emitted),
                     proposed_with_bindings=totals['bound'], bound_values=totals['values'],
                     unmatched_value_mentions=totals['unmatched_values'], mean_calls=totals['calls']/n,
                     replies_with_digits=totals['numeric_replies'], replies_with_new_digits=totals['novel_digits'],
                     latency=_timing(latency)),
        surface=dict(exact=exact, rate=exact/n, distinct_emitted=len(responses),
                     most_common_count=max(responses.values(), default=0),
                     **{k: dict(n=totals[k], exact=totals[k+'_exact'], rate=ratio(totals[k+'_exact'], totals[k]))
                        for k in ('seen', 'unseen')}),
        probes={k: dict(v) for k, v in probes.items()},
        interpretation=[
            'Teacher-forced histories. Text, coverage and time are before the output reader.',
            'Action and effect labels are proxies. AB predicts B, ABA predicts the reaction to the logged action.',
            'Paired deltas are micro averages with conversation-clustered normal 95% intervals. Lower Brier is better.',
            'Counterfactuals change a whole turn. Stale lexical mentions and novel digits are diagnostics only.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--modules', nargs='+', type=int, required=True, help='held-out module IDs')
    parser.add_argument('--max-dialogs', type=int)
    parser.add_argument('--split', choices=('all','train','test'), default='all',
                        help='optional CSV partition filter inside held-out modules')
    parser.add_argument('--no-effects', action='store_true', help='disable the effect term in planner ranking')
    parser.add_argument('--no-vsa', action='store_true', help='disable VSA similarity in planner ranking')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--events', type=Path, help='optional private JSONL with normalized proposals and sources')
    args = parser.parse_args()
    modules = args.modules
    if not modules or len(set(modules)) != len(modules) or min(modules) < 0:
        parser.error('supply distinct non-negative module IDs')
    if args.max_dialogs is not None and args.max_dialogs <= 0:
        parser.error('--max-dialogs must be positive')
    paths = [p.resolve() for p in (args.model, args.out, args.events) if p]
    if len(set(paths)) != len(paths):
        parser.error('use separate files for the model, metrics and events')
    model = Policy.load(args.model)
    model.use_effects = not args.no_effects
    model.use_vsa = not args.no_vsa
    manifests = {}
    for n in modules:
        with (corpus.folder(f'scale-soda-{n:04d}') / 'manifest.csv').open(encoding='utf8') as stream:
            manifests[n] = next(csv.DictReader(stream))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.events:
        args.events.parent.mkdir(parents=True, exist_ok=True)
    data = dialogs(modules, max_dialogs=args.max_dialogs, split=args.split)
    if args.events:
        with args.events.open('w', encoding='utf8') as stream:
            report = evaluate(model, data, events=stream)
    else:
        report = evaluate(model, data)
    report.update(model_sha256=sha256(args.model.read_bytes()).hexdigest(), modules=modules, manifests=manifests,
                  max_dialogs=args.max_dialogs, split=args.split, argv=sys.argv[1:],
                  ranking=dict(use_effects=model.use_effects, use_vsa=model.use_vsa))
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + '\n', encoding='utf8')
    print(f"{report['dialogues']} dialogues, {report['pairs']} replies, {report['recorded_ABA']} reactions. {args.out}")


if __name__ == '__main__':
    main()
