"""Break down visible edit failures. Replay the actual calls with and without earlier mistakes."""
import json
import sys
from collections import Counter, defaultdict

from compare import SPEC, WORK, Request, episodes, fingerprint, initial_state, live_step, parse, verify, visible


def mismatch(row):
    metrics = row['metrics']
    for key in ('first_tool', 'tool_sequence', 'tool_arguments'):
        if not metrics[key]:
            return key
    return 'matching_program'


def details(row):
    target = parse(row['target'])
    if not row['metrics']['tool_sequence']:
        ops = row['proposed_tools']
        for i, expected in enumerate(target):
            if len(ops) <= i or ops[i] != expected.type:
                return expected.type + ' -> ' + (ops[i] if i < len(ops) else 'stop')
        return 'extra ' + ops[len(target)]
    # Refused VSS attempts may not contain the unfinished call.
    if row['error'] and len(parse(row['program'])) < len(target):
        return 'unfinished call'
    for a, b in zip(target, parse(row['program']), strict=True):
        for key, *_ in a.slots:
            if a.get(key) != b.get(key):
                return a.type + '/' + key
    return 'matching program' if row['metrics']['tool_arguments'] else 'other argument'


def audit(model):
    folder = SPEC.parent / 'comparison'
    meta = json.loads((folder / (model+'-total.json')).read_text())
    assert meta['manifest'] == fingerprint() and meta['model'] == model
    runs = json.loads((WORK / (model+'-test.json')).read_text())
    groups = defaultdict(list)
    attempts = Counter()
    for row in runs:
        groups[row['i']].append(row)
        if 'board' in row['metrics']:
            attempts[row['source']] += 1
    failures = Counter()
    inherited = Counter()
    sources = Counter()
    causes = Counter()
    examples = {}
    restored = Counter()
    for i, episode in enumerate(episodes(('test',))):
        log = groups.pop(i)
        if not any(r['metrics'].get('board') is False for r in log):
            continue
        current = expected = initial_state(episode[0])
        for row, step in zip(log, episode, strict=True):
            assert all(row[k] == step[k] for k in ('session', 'turn', 'text', 'source'))
            assert step['calls'] == row['target']
            before, gold = current, expected
            expected, _ = live_step(gold, step)
            def apply(session):
                return verify(Request(session, step['text'], step['syntax']), row['program'])
            # Errors roll back the entire edit, including a partial or invalid proposal.
            if not row['error']:
                result = apply(before)
                assert not result.error and result.response == row['reply']
                current = result.session
            if row['metrics'].get('board') is not False:
                continue
            assert visible(gold) != visible(expected)
            assert row['error'] or visible(current) != visible(expected) or not row['reply'].strip()
            category = mismatch(row)
            failures[category] += 1
            sources[row['source']] += 1
            detail = details(row)
            causes[detail] += 1
            exhibits = {k:row[k] for k in ('session','turn','text','program','target','error')}
            examples.setdefault(detail, exhibits)
            if category == 'matching_program':
                retried = apply(gold)
                if not retried.error and retried.response.strip() and visible(retried.session) == visible(expected):
                    restored['same_calls_on_expected_start'] += 1
                if visible(gold) != visible(before):
                    inherited['different_visible_board'] += 1
                elif before.dump() != gold.dump():
                    inherited['different_session_only'] += 1
                else:
                    inherited['same_session'] += 1
    correct, total = meta['counts']['board']
    assert not groups and sum(attempts.values()) == total and sum(failures.values()) == total - correct
    strict = [r for r in runs if 'board' in r['metrics'] and not r['metrics']['success']]
    note = dict(model=model, dataset=fingerprint(), edits=total, board_correct=correct,
                board_correct_but_strict_failed=sum(r['metrics']['board'] for r in strict),
                failure_partition=failures, first_difference=dict(causes.most_common()),
                matching_program_previous_state=inherited, matching_program_replay=restored,
                failed_by_source={k:[sources[k], attempts[k]] for k in sorted(attempts)},
                examples={k:examples[k] for k,_ in causes.most_common(5)})
    (folder / (model+'-edits.json')).write_text(json.dumps(note, indent=2, ensure_ascii=False)+'\n')
    print(model, failures, inherited, restored, causes.most_common(6))


if __name__ == '__main__':
    for mode in sys.argv[1:]:
        audit(mode)
