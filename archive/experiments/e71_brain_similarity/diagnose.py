"""Post-hoc localization. Use panel labels only to inspect where a known mention is lost."""
from collections import Counter, defaultdict
import json

import numpy as np

from bootstrap import published
from encode import panel
from inputs import WORK, ROOT
from memory_control import fixture
from stars71 import Bank, DIST, NLU
from wirevm.tools.brain_similarity import Tracks, unit


def main():
    spec = json.loads((ROOT/'recall.json').read_text())
    trace = published(spec['domain'],spec['manifest_sha256'])
    sessions = {r['id']:r for r in panel()}
    trees = {}
    for part in WORK.glob('memory*.jsonl'):
        for line in part.open():
            x = json.loads(line)
            trees[x['text']] = x['tree']
    vocab = json.loads((DIST/'vocab.json').read_text())
    v = np.load(DIST/'vec128.f16.npy').astype(np.float32)
    tracks = Tracks(NLU,vocab,v)
    from sstar import Space, compile_tree
    native = Space()
    bank = Bank('memory')
    delta = max(float(abs(unit(compile_tree(native,tree)[0])-bank('B',s)).max()) for s,tree in trees.items())
    assert delta < 1e-6
    stats = defaultdict(Counter)
    contrasts = {}
    for r in trace:
        if r['condition']!='full' or r['eligible']!='1':
            continue
        row = sessions[r['id']]
        owner = r['owner']
        lines,_,target,other = fixture(row,owner)
        correct, competing = lines[target], lines[other]
        question = row[owner+'_question']
        field = row['field']
        alias = row['alias'] if row['synonym']=='1' else field
        stats_key = 'renamed' if row['synonym']=='1' else 'same'
        stats[stats_key]['n'] += 1
        stats[stats_key]['root_change'] += int(trees[question]['wires'][trees[question]['top'][0]]['t']
                != trees[correct]['wires'][trees[correct]['top'][0]]['t'])
        stars = []
        for s,w in [(question,alias),(correct,field),(competing,competing.lower().split()[1])]:
            t = trees[s]
            pos = t['words'].index(w)
            ix = [i for i,node in enumerate(t['wires']) if [pos,'head'] in node['w']]
            if len(ix)!=1 or t['wires'][ix[0]]['t']!='nominal':
                break
            stars.append(unit(compile_tree(native,t)[1][ix[0]]))
        if len(stars)==3:
            q,a,b = stars
            stats[stats_key]['three_nominals'] += 1
            stats[stats_key]['identical_nominal'] += int(np.array_equal(q,a))
            stats[stats_key]['closer_nominal'] += int(q@a>q@b)
        stats[stats_key]['closer_message'] += int(
            bank.cosine('B',question,correct)>bank.cosine('B',question,competing))
        if stats_key=='renamed':
            contrasts[field] = [alias,competing.lower().split()[1]]
    words = {}
    for field,(alias,other) in sorted(contrasts.items()):
        rec = dict(alias=alias,other=other,missing=sorted({alias,field,other}-tracks.lex.keys()))
        for track,fn in [('identity',tracks.word.f),('projected',tracks.dist.f)]:
            rec[track] = [float(unit(fn(alias)) @ unit(fn(w))) for w in (field,other)]
        if not rec['missing']:
            rec['raw'] = [float(v[tracks.lex[alias]] @ v[tracks.lex[w]]) for w in (field,other)]
        words[field] = rec
    report = dict(native_max_error=delta,trees=len(trees),eligible=stats,properties=words)
    (ROOT/'localization.json').write_text(json.dumps(report,indent=2)+'\n')
    print(delta,stats)
    for key in ['raw','identity','projected']:
        scores = [r[key] for r in words.values() if key in r]
        print(key,len(scores),sum(a>b for a,b in scores))


if __name__=='__main__':
    main()
