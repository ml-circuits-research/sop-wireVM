"""Does a compressed graph let the same reasoner justify a directed classification?"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

from wirevm.converse import open_chat
from wirevm.importers.wordnet import SOURCE, SHA, PACK
from wirevm.tools.ontology import HERE, Inference

ROOT = Path(__file__).parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference(source):
    """Independent reference traversal using inverse hyponyms (~), absent from the pack."""
    assert digest(source) == SHA
    labels, domains = {}, {}
    parents = defaultdict(list)
    with ZipFile(source) as z:
        for row in z.read('wordnet31/index.noun').decode().splitlines():
            if row[:1].isspace():
                continue
            f = row.split()
            if f[0].isalpha() and int(f[2]) == 1 and int(f[-2]) > 0:
                labels.setdefault(f[-1], f[0])
        for row in z.read('wordnet31/data.noun').decode().splitlines():
            if not row[:1].isdigit():
                continue
            words = row.partition('|')[0].split()
            domains[words[0]] = words[1]
            for i, tok in enumerate(words):
                if tok == '~':
                    parents[words[i+1]].append(words[0])

    def above(key):
        queue, depth = [key], {key:0}
        for node in queue:
            for sup in parents[node]:
                if sup not in depth:
                    queue.append(sup)
                    depth[sup] = depth[node]+1
        return depth

    return labels, domains, above


def panel(source):
    labels, domains, above = reference(source)
    pairs = []
    for sub in sorted(labels, key=lambda s:hashlib.sha256(s.encode()).digest()):
        if domains[sub] not in ('05','06','20'):
            continue
        for sup, depth in above(sub).items():
            if sup in labels and 3 <= depth <= 6 and sub not in above(sup):
                pairs.append((labels[sub], labels[sup], depth))
                break
        if len(pairs) == 100:
            break
    assert len(pairs) == 100
    return pairs


def query(x, y):
    article = 'an' if y[0] in 'aeiou' else 'a'
    return f'Is every {x} {article} {y}?'


def experiment(bot, reason, source):
    pairs = panel(source)
    prompts = [q for a,b,_ in pairs for q in (query(a,b),query(b,a))]
    readings = dict(zip(prompts, bot.reader.read(prompts, jobs=4, chunk=50)))
    results = {}
    for enabled in [False, True]:
        counts = Counter()
        for a,b,depth in pairs:
            calls = [reason.ask([], readings[q], use_edges=enabled) if readings[q] else {'status':'unread'}
                     for q in (query(a,b), query(b,a))]
            forward, reverse = [c['status'] for c in calls]
            counts['forward_'+forward] += 1
            counts['reverse_'+reverse] += 1
            counts['both'] += int(forward == 'supported' and reverse == 'unknown')
        results['edges_on' if enabled else 'edges_off'] = dict(counts)
        print(enabled, counts, flush=True)
    return dict(pairs=len(pairs), digest=hashlib.sha256(json.dumps(pairs).encode()).hexdigest(),
                depth=Counter(n for _,_,n in pairs), **results)


def composition(bot, reason):
    cases = [
        (['Mia owns Rex.', 'Dan owns Leo.', 'Rex is a poodle.', 'Leo is a bicycle.'], 'Mia'),
        (['Mia owns Rex.', 'Dan owns Leo.', 'Rex is a bicycle.', 'Leo is a poodle.'], 'Dan'),
        (['Mia owns Rex.', 'Dan owns Leo.', 'Rex is a bicycle.'], None),
        (['Leo is a bicycle.', 'Rex is a poodle.', 'Dan owns Leo.', 'Mia owns Rex.'], 'Mia'),
        (['Mia owns Rex.', 'Rex is not a poodle.'], None)]
    question = 'Who owns a mammal?'
    rows = []
    for texts, target in cases:
        sops = bot.reader.read(texts+[question])
        result = reason.ask(sops[:-1], sops[-1])
        without = reason.ask(sops[:-1], sops[-1], use_edges=False)
        names = result.get('bindings', [])
        surface = bot.surfaces.get(names[0]+'.') if len(names)==1 else None
        output = surface['output'] if surface else None
        ok = (target is None and result['status']=='unknown') or (
            target is not None and output==target+'.' and result['status']=='supported')
        rows.append(dict(facts=texts, question=question, expected=target, match=ok, output=output,
                         edges_off=without['status'], edges_on=result['status']))
        if len(rows)==1:
            (ROOT/'proof.json').write_text(json.dumps(dict(**result, syntax=sops, realized=surface),
                                                    indent=2)+'\n')
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    args = parser.parse_args()
    bot, reason = open_chat(strategy='toolVSS'), Inference()
    graph = reason.nouns
    files = [PACK, HERE/'inference.sop', HERE/'inference.csv']
    report = dict(reader=bot.reader.cache_key, source=SHA, files={f.name:digest(f) for f in files},
                  bytes=sum(f.stat().st_size for f in files), synsets=len(graph.labels),
                  names=len(graph.senses), links=Counter(k for row in graph.links.values()
                    for k,ids in row.items() for _ in ids),
                  classes=experiment(bot, reason, args.source), owners=composition(bot,reason))
    print(report['owners'])
    (ROOT/'results.json').write_text(json.dumps(report,indent=2)+'\n')
