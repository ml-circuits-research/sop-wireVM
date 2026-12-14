"""Count ambiguous codes implied by the old commutative sum, irrespective of dimension."""
from collections import Counter, defaultdict
import json

from recovery import DATA, sample
from refs import relative
from wirevm import lexicon
from wirevm.sop import parse, STR
from wirevm.vss import Predictor


def signature(entry):
    t, slots = entry
    return t, tuple(sorted((k, kind, tuple(sorted(v.lower().split())) if kind == STR else v)
                           for k, kind, v in slots))


def main():
    groups = defaultdict(set)
    for sop in lexicon.training(DATA):
        for entry in relative(parse(sop)):
            groups[signature(entry)].add(entry)
    collision = Counter()
    for _, reply in sample():
        for entry in relative(parse(reply['circuits'][0])):
            group = groups.get(signature(entry), set())
            if entry not in group:
                continue
            collision['known'] += 1
            if len(group) > 1:
                collision['ambiguous'] += 1
                t, slots = entry
                lower = tuple((k, kind, v.lower() if kind == STR else v) for k, kind, v in slots)
                case_only = all(tuple((k, kind, v.lower() if kind == STR else v) for k, kind, v in other)
                                == lower for _, other in group)
                collision['case_only'] += case_only
    params = {f'{d}x{layers}': sum(p.numel() for p in Predictor(512, layers, d).parameters())
              for d, layers in [(512, 8), (1024, 8), (2048, 8), (4096, 8), (4096, 7)]}
    print(json.dumps(dict(data=DATA, seed=1, entries=sum(map(len, groups.values())), signatures=len(groups),
                          ambiguous_groups=sum(len(g)>1 for g in groups.values()),
                          sample=collision, parameters=params), indent=2))


if __name__ == '__main__':
    main()
