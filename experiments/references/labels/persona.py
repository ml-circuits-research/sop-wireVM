"""Census of dev SODA messages labelled as a question about the assistant."""
import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path

from evaluate import tests

HERE = Path(__file__).resolve().parent


def census():
    samples = []
    for _, groups in tests('typed', 'dev'):
        for group in groups:
            for r in group:
                if r.get('example') == 'context' or r['source'] != 'soda':
                    continue
                if 'tool.dialog-reply ' in r['calls'] and 'choice=$speech.self-' in r['calls']:
                    samples.append((r['session'], r['text'], r['calls'].split('choice=$speech.')[-1]))
    assert len(samples) == len({s[0] for s in samples}) == 34
    return samples


def check(data):
    with (HERE / 'persona.csv').open() as f:
        classified = list(csv.DictReader(f))
    judgments = {}
    for i, ((session, _, label), verdict) in enumerate(zip(data, classified, strict=True), 1):
        assert int(verdict["index"]) == i and verdict["label"] == label
        assert verdict["match"] in ("P", "I", "U")
        judgments[session] = label, verdict["match"]
    print(Counter(m for _, m in judgments.values()))
    for mode in ("toolVSS", "wireVSS"):
        counts = Counter()
        with (Path(os.environ['R']) / (mode + '-own.jsonl')).open() as f:
            subset = [r for r in map(json.loads, f) if r['source'] == 'soda' and r['session'] in judgments]
        assert len(subset) == len({r['session'] for r in subset}) == len(judgments)
        for r in subset:
            label, match = judgments[r['session']]
            assert r['gold_calls'][0]['args']['choice'] == 'speech.' + label
            counts[match, r['ok']] += 1
        print(mode, counts)


if __name__ == "__main__":
    samples = census()
    if sys.argv[1:] == ['show']:
        for i, (_, text, label) in enumerate(samples, 1):
            print(i, label, text)
    else:
        check(samples)
