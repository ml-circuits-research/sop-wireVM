"""Compute membership flags for scoring only. Never pass a symbolic training example to Compose."""
import argparse
from pathlib import Path
import json
from recovery import sample
from refs import relative
from wirevm import corpus
from wirevm.sop import parse


def membership(targets):
    unknown = set(targets)
    wires = {w for row in targets for w in row}
    result = {}
    for name in ['soda-spacy-v1', 'smoltalk-spacy-v1', 'stories-spacy-v1']:
        for _, split, turns in corpus.load(name):
            if split != 'train' or not all(all(t['circuits']) for t in turns) or (len(turns) == 1 and turns[0]['role']):
                continue
            for t in turns:
                for sop in t['circuits']:
                    row = tuple(relative(parse(sop)))
                    unknown.discard(row)
                    wires.difference_update(row)
        result[name] = dict(new_circuits=sum(row in unknown for row in targets),
                            new_wires=sum(w in wires for row in targets for w in row))
    return result, unknown, wires


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--generated', type=Path, help='directory with free outputs including SOP for scoring')
    args = ap.parse_args()
    if not args.generated:
        targets = [tuple(relative(parse(t['circuits'][0]))) for _, t in sample()]
        result, unknown, wires = membership(targets)
        print(json.dumps(dict(cumulative=result, new=[[row in unknown, [w in wires for w in row]]
                                                      for row in targets])))
        return
    samples = {}
    for mode in ['wireVSS', 'circuitVSS', 'searchVSS']:
        samples[mode] = [(tuple(relative(parse(r['sop']))), r['valid'], r['same'])
                         for r in json.loads((args.generated / (mode + '.json')).read_text())['examples'] if r['sop']]
    _, unknown, wires = membership([row for replies in samples.values() for row, _, _ in replies])
    scores = {}
    for mode, replies in samples.items():
        scores[mode] = dict(finished=len(replies), new=sum(row in unknown for row, _, _ in replies),
                            valid_new=sum(valid and row in unknown for row, valid, _ in replies),
                            distinct_valid_new=len({row for row, valid, _ in replies if valid and row in unknown}),
                            same_new=sum(same and row in unknown for row, _, same in replies),
                            distinct_new_wires_in_valid=len({w for row, valid, _ in replies if valid
                                                             for w in row if w in wires}))
    print(json.dumps(scores, indent=2))


if __name__ == '__main__':
    main()
