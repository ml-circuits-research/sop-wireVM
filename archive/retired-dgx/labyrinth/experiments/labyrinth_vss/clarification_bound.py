"""Development-only oracle diagnostic. No training, text generation or live lookup.

From the repository root at fcdbc2e9 or compatible, pass --dev /path/to/sgd/dev
for Google SGD e852981ae34990f4358979625854259302feaa78. Only dev is read.
Optional --ledger /path/to/sop-llm-dataset/dataset/toolVSS/effects-dev-auto-v1
includes a diagnostic subset where the published combined field set was correct.
The reference *fields* are supplied to every arm, including the static lookup.
The reference *values* are scoring data; no candidate or split is chosen with them.
"""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys

from experiments.e37_planning.services import revision
from experiments.e82_destinations.observations import samples
from wirevm.tools.effects import revealed, lookup
from wirevm.tools.destinations import compatible

# Upstream streams.py imports "source" from the discourse experiment by name.
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / 'discourse'))
try:
    from experiments.effects.streams import stream, strip_annotations, half, key
finally:
    sys.path.pop(0)

DEV = 'fe10f5b52b7cbbfa1b3483ea57412d84d1d0a15eb527bde5804a58d7aa39ad49'
PIN = 'e852981ae34990f4358979625854259302feaa78'
LEDGER_PIN = '75e6eb8e4126f41ceda6c5395d5fc4d182f480e1'


def read_mask(folder, manifest_sha):
    # The manifest itself is authenticated against the upstream report. The
    # numerical mask is used ONLY to stratify already evaluated observations.
    mask = {}
    manifest = gzip.decompress((folder / 'manifest.csv.gz').read_bytes())
    if hashlib.sha256(manifest).hexdigest() != manifest_sha:
        raise ValueError('Unknown effects-dev-auto-v1 manifest.')
    for p in csv.DictReader(io.StringIO(manifest.decode())):
        raw = gzip.decompress((folder / p['part']).read_bytes())
        if (hashlib.sha256(raw).hexdigest() != p['sha256_uncompressed'] or
                len(raw.splitlines()) != 1 + int(p['records'])):
            raise ValueError('Bad effects-dev-auto-v1 ledger part.')
        for row in csv.DictReader(io.StringIO(raw.decode())):
            item = (row['dialogue'], int(row['turn']))
            if item in mask or row['combined_axes'] not in ('0', '1'):
                raise ValueError('Duplicate or malformed ledger row.')
            mask[item] = row['combined_axes'] == '1'
    return mask


def corpus(dev):
    files = [dev / f'dialogues_{i:03}.json' for i in range(1, 21)]
    schema = dev / 'schema.json'
    dig = hashlib.sha256()
    for path in [*files, schema]:
        dig.update(path.read_bytes())
    if dig.hexdigest() != DEV or revision != PIN:
        raise ValueError('Expected pinned SGD dev JSON bytes and matching E37 revision.')
    axes = {s['service_name']: tuple(k['name'] for k in s['slots'])
            for s in json.loads(schema.read_bytes())}
    for path in files:
        for dialogue in json.loads(path.read_bytes()):
            yield axes, dialogue


def blind(axes, records, visible, goals):
    """A fixed test of one-step discriminators. No target values enter here."""
    current = lookup(axes, records, visible, goals)
    survivors = compatible(records, visible, axes)
    if current:
        return current, survivors, None
    # Evaluate all possible answers to each eligible question. One answer
    # should identify a goal tuple, not necessarily a unique record.
    options = []
    for k in sorted(set(axes) - set(goals)):
        choices = {r.get(k) for r in survivors}
        if len(choices) < 2 or not all(choices):
            continue
        responses = {}
        for v in sorted(choices):
            # The original constraints are retained even for an axis
            # previously disclosed as a set of alternatives.
            responses[v] = lookup(axes, survivors, [(k, (v,))], goals)
        unresolved = sum(not responses[r[k]] for r in survivors)
        options.append((unresolved, len(choices), k, responses))
    return current, survivors, min(options) if options else None


def reference(row):
    sets = {k: set() for k in row['requested']}
    for k, values in row['answer']:
        if k in sets:
            sets[k].update(values)
    if any(len(v) != 1 for v in sets.values()):
        raise ValueError('Missing or conflicting SGD development reference.')
    return {k: next(iter(v)) for k, v in sets.items()}


def score(gold, records, current, survivors, question):
    """A perfect row pointer and an ideal answer to one automatically selected field."""
    match = lambda r: all(r.get(k) == v for k, v in gold.items())
    hits = [r for r in survivors if match(r)]
    flags = dict(
        exact=int(current == gold), wrong=int(bool(current) and current != gold),
        unavailable=int(not current),
        missing_from_snapshot=int(not any(map(match, records))),
        excluded_by_visible=int(not hits and any(map(match, records))),
        refused_recoverable_by_row=int(not current and bool(hits)),
        refused_without_full_target=int(not current and not hits),
        refused_with_question=int(not current and question is not None),
        refused_with_universal_question=0, refused_with_binary_universal_question=0,
        refused_with_universal_at_most_5_options=0, refused_solved_on_all_gold_rows=0,
    )
    arity = None
    if question is not None:
        unresolved, choices, k, answers = question
        flags['refused_with_universal_question'] = int(not unresolved)
        flags['refused_with_binary_universal_question'] = int(not unresolved and choices == 2)
        flags['refused_with_universal_at_most_5_options'] = int(not unresolved and choices <= 5)
        flags['refused_solved_on_all_gold_rows'] = int(
            bool(hits) and all(answers[r[k]] == gold for r in hits))
        if not unresolved:
            arity = choices
    return flags, arity


def run(dev, ledger=None):
    reference_results = json.loads((HERE / 'effects' / 'dev-results.json').read_bytes())
    mask = read_mask(ledger, reference_results['manifest']) if ledger is not None else None
    names = ['requests', 'single', 'multiple']
    if mask is not None:
        names.extend(['combined_exact_' + k for k in names])
    groups = {k: (Counter(), Counter()) for k in names}
    ids, dialogs, support, negatives = set(), set(), 0, 0
    for axes, d in corpus(dev):
        annotated = {key(r): r for r in samples(d) if half(r)}
        for r, before, future in stream(strip_annotations(d), False):
            if not half(r):
                support += 1
                continue
            if future is not None or key(r) in ids:
                raise ValueError('Duplicate scored turn or unredacted response.')
            ids.add(key(r))
            scoring_row = annotated.pop(key(r))
            goals = tuple(scoring_row['requested'])
            if not goals:
                negatives += 1
                continue
            dialogs.add(r['dialogue'])
            o = r['obs']
            fields = axes[o['service']]
            visible = revealed(o['rows'], fields, before)
            frozen = blind(fields, o['rows'], visible, goals)
            flags, arity = score(reference(scoring_row), o['rows'], *frozen)
            labels = ['requests', 'multiple' if len(goals) > 1 else 'single']
            if mask is not None and mask[key(r)]:
                labels.extend(['combined_exact_' + k for k in labels])
            for group in labels:
                stats, hist = groups[group]
                stats['n'] += 1
                stats.update(flags)
                if arity is not None:
                    hist[arity] += 1
        if annotated:
            raise ValueError('Annotated and stripped populations disagree.')
    if mask is not None and ids != set(mask):
        raise ValueError('Published ledger IDs differ from scored turns.')
    expected = json.loads((HERE / 'effects' / 'dev-decisions.json').read_bytes())
    if (len(ids), support, negatives, len(dialogs)) != (
            expected['scored'], expected['support'], reference_results['negative']['n'],
            reference_results['requests']['dialogues']):
        raise ValueError('Population differs from upstream.')
    table = {}
    for k, (stats, hist) in groups.items():
        if k in reference_results:
            ref = reference_results[k]
            if (stats['n'], stats['exact']) != (ref['n'], ref['totals']['supplied']['values']):
                raise ValueError('Reference-field lookup differs from upstream.')
        parent = k.removeprefix('combined_exact_')
        if parent != k and parent in reference_results:
            trained = reference_results[parent]['totals']['combined']
            if (stats['n'], stats['exact']) != (trained['axes'], trained['values']):
                raise ValueError('Combined subset differs from frozen results.')
        if stats['n'] != stats['exact'] + stats['wrong'] + stats['unavailable']:
            raise ValueError('Non-exhaustive decomposition.')
        table[k] = dict(stats,
                        row_oracle_total=stats['exact'] + stats['refused_recoverable_by_row'],
                        one_field_ideal_total=stats['exact'] + stats['refused_solved_on_all_gold_rows'],
                        universal_arity_histogram={str(n): count for n, count in sorted(hist.items())})
    return dict(
        ledger=None if mask is None else dict(
            url='https://github.com/ml-circuits-research/sop-llm-dataset/tree/'+LEDGER_PIN
                +'/dataset/toolVSS/effects-dev-auto-v1',
            sha256=reference_results['manifest'],
            interpretation='Only combined_axes==1 among nonempty requests. This is conditional on exact'
                           ' predicted field sets. The selection mask cannot be used at inference.'),
        source='https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/'+PIN,
        dev_sha256_concatenated_sorted_json=DEV, wirevm='fcdbc2e9fc9b554791969574ed46a63ffcb0f5a5',
        split='dev. Odd SHA-256 dialogue IDs. No fitting. Even IDs counted only.',
        scored=len(ids), support=support, negative=negatives, request_dialogues=len(dialogs),
        metric='Exact complete field/value set before rendering. Reference field names supplied.',
        assumptions=[
            'A row oracle identifies a compatible snapshot row with the entire recorded value tuple after refusal.',
            'A one-field question excludes requested fields and requires every survivor to have an answer.',
            'Minimize unresolved rows, then number of answer choices, then field name. No gold values used.',
            'Universal means every answer cell of the partition yields a complete tuple by consensus.',
            'An ideal answer is the exact value on the intended row. Require success for every surviving row matching the reference.',
            'No new evidence other than row choice. Static wrong answers are not retried. No human answer or rendered text was tested.'
        ], groups=table)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dev', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--ledger', type=Path, help='Pinned effects-dev-auto-v1 directory')
    args = parser.parse_args()
    result = run(args.dev, args.ledger)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(result['groups']['requests'])


if __name__ == '__main__':
    main()
