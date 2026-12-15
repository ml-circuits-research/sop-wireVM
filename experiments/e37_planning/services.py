"""Audit the official SGD training split only, without treating annotations as executed VM calls."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import tarfile

revision = 'e852981ae34990f4358979625854259302feaa78'
source = Path('../external-data/schema-guided-dialogue') / revision / 'source.tar.gz'


def audit():
    counts = Counter()
    services = Counter()
    methods = Counter()
    outputs = defaultdict(set)
    with tarfile.open(source, 'r|gz') as archive:
        for member in archive:
            parts = member.name.split('/')
            if len(parts) != 3 or parts[1] != 'train' or not parts[2].startswith('dialogues_'):
                continue
            counts['files'] += 1
            for dialogue in json.load(archive.extractfile(member)):
                counts['dialogues'] += 1
                calls = []
                for turn in dialogue['turns']:
                    if turn['speaker'] != 'SYSTEM':
                        continue
                    counts['assistant_turns'] += 1
                    active = [f for f in turn['frames'] if f.get('service_call')]
                    if active:
                        counts['turns_with_call'] += 1
                    for frame in active:
                        entry = frame['service_call']
                        service = frame['service']
                        services[service] += 1
                        methods[service + '/' + entry['method']] += 1
                        calls.append(service)
                        counts['calls'] += 1
                        rows = frame.get('service_results')
                        if rows is None:
                            counts['absent_results'] += 1
                            continue
                        counts['recorded_results'] += 1
                        bucket = 'empty' if not rows else 'one' if len(rows)==1 else 'many'
                        counts[bucket] += 1
                        # List order alone should never produce different results here.
                        key = (service, json.dumps(entry, sort_keys=True))
                        values = sorted(json.dumps(row, sort_keys=True) for row in rows)
                        outputs[key].add(hashlib.sha256(json.dumps(values).encode()).digest())
                counts['dialogues_with_calls'] += bool(calls)
                counts['dialogues_with_multiple_calls'] += len(calls) > 1
                counts['dialogues_calling_multiple_services'] += len(set(calls)) > 1
    assert counts['dialogues'] and counts['calls'] == counts['recorded_results'] + counts['absent_results']
    counts['unique_recorded_requests'] = len(outputs)
    counts['requests_with_different_recorded_results'] = sum(len(sets)>1 for sets in outputs.values())
    return dict(revision=revision, archive_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                split='train', counts=counts, services=services, methods=methods)


if __name__ == '__main__':
    report = audit()
    print(report['counts'], len(report['services']), len(report['methods']))
    Path(__file__).with_suffix('.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
