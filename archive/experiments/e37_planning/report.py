"""Summarize matched runs without pooling repeated measurements of the same questions."""
from collections import Counter
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parent
work = Path(os.environ.get('WIREVM_DATA', '../external-data/wirevm')) / 'e37'


def summarize(tag, run, coverage):
    traces = json.loads((work / (tag + '-traces.json')).read_text())
    memory = Counter()
    roles = {}
    mix = {}
    for task, counts in run['results'].items():
        if task.startswith('mix/'):
            split = task.split('/')[-1]
            mix.setdefault(split, Counter()).update(counts)
        elif task.startswith('names/'):
            successes = [ok for name, _, ok, _ in traces if name == task]
            # panel() always emits visitor then assistant for each fixed set of facts.
            assert len(successes) == counts['total'] == 64 and sum(successes) == counts['correct']
            # The remembered facts and their identifiers are identical for both questions.
            stops = [trace[-1] if trace and ' tool.halt ' in trace[-1] else None
                     for name, _, _, trace in traces if name == task]
            identical = sum(a == b and a is not None for a,b in zip(stops[0::2], stops[1::2]))
            roles[task] = dict(same_halt=identical, visitor=sum(successes[0::2]), assistant=sum(successes[1::2]),
                               both=sum(a and b for a,b in zip(successes[0::2], successes[1::2])),
                               contexts=len(successes)//2)
        else:
            memory.update(counts)
    assert memory['total'] == sum(coverage.values())
    assert memory['direct'] == coverage['current_wire']
    assert memory['lookup'] == coverage['retrieved_wire']
    assert memory['lookup_ok'] <= memory['brought_target'] <= memory['lookup']
    memory['short_path'] = memory['direct'] + memory['lookup']
    memory['short_path_ok'] = memory['direct_ok'] + memory['lookup_ok']
    assert memory['correct'] == memory['short_path_ok'] + memory['unavailable_ok']
    return dict(memory=memory, roles=roles, mix=mix)


def main():
    coverage = json.loads((root / 'coverage.json').read_text())['test']
    runs = {}
    reference = None
    for seed in (1, 2):
        for mode in ('step', 'plan'):
            tag = f'{mode}-{seed}'
            run = json.loads((root / (tag + '.json')).read_text())
            assert (run['mode'],run['seed']) == (mode,seed)
            signature = {k: run[k] for k in ('trace_digest','train','train_steps','epochs','menu','labeled_calls')}
            if reference is None:
                reference = signature
            assert signature == reference
            runs[tag] = summarize(tag,run,coverage)
            print(tag, runs[tag]['memory'], runs[tag]['roles'])
    summary = dict(trace_digest=reference['trace_digest'], runs=runs)
    (root / 'summary.json').write_text(json.dumps(summary, indent=2)+'\n')


if __name__ == '__main__':
    main()
