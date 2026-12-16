"""Independent deployment check and secondary controlled navigation diagnostic."""
import json
import os
from pathlib import Path
from fit_effects import OUT, ROOT, HERE, sha, SPLITS, SEEDS
from linked_live import make, attach
from provenance_live import ARCHIVE
from streams import key
from experiments.conditional_navigation.replay import project, run, grade


def check(split, weights, arm, expected, directory=OUT):
    s, maps, cases = make(split,quote=True,weights=weights,isolate=True)
    data = json.loads((directory/(split+'.json')).read_bytes())
    assert data['keys']==[list(key(r)) for r in cases]
    goals = data['decisions'][str(SEEDS[0])][arm]
    count = mismatch = 0
    for r, goal in zip(cases,goals,strict=True):
        prompt = attach(s,maps,r)
        result = s.ask(prompt)
        count += int(result['grounded'])
        mismatch += int(list(s.proposed)!=goal)
    summed = sum(expected[block][metric]['counts'][arm][0] for block,metric in
                 (('requests','correct'),('requests','wrong'),('idle','spoken')))
    output = dict(replayed=len(cases),mismatches=mismatch,delivered=count,expected=summed)
    panel = ROOT.parent/'conditional_navigation'
    raw = (Path(os.environ['A'])/'conditional-navigation'/(split+'.json')).read_bytes()
    assert sha(raw)==json.loads((panel/'worlds.json').read_bytes())[split]['sha256']
    groups = json.loads(raw)
    scores = []
    for g in groups:
        flags = []
        for question in g['questions']:
            index = maps[g['service']]
            sop, selected = project(s, index, g['facts'],question['text'])
            outcomes = []
            for other in (1,2):
                pair = [g['records'][0],g['records'][other]]
                for ordered in (pair,pair[::-1]):
                    result = run(s,index,g['facts'],ordered,sop,selected,None)
                    outcomes.append(grade(result,ordered,question['target'])['efficient'])
            flags.append(all(outcomes))
        scores.append(flags)
    output.update(original=sum(r[0] for r in scores),crossed=sum(all(r) for r in scores if len(r)>1))
    print(split,arm,output,flush=True)
    return output


if __name__=='__main__':
    report = json.loads((HERE/'results.json').read_bytes())
    archive = OUT/'request-effects.npz'
    assert sha(archive.read_bytes())==json.loads((HERE/'manifests.json').read_bytes())['archive']['sha256']
    assert sha(ARCHIVE.read_bytes())==json.loads((ROOT/'provenance-live.json').read_bytes())['sha256']
    results = {}
    for split in SPLITS:
        assert sha((OUT/(split+'.json')).read_bytes())==report['hashes'][split]
        results[split] = {arm:check(split,w,arm,report['results'][split])
                          for arm,w in [('prior',ARCHIVE),('equivalent',archive)]}
    (HERE/'replay.json').write_text(json.dumps(results,indent=2)+'\n')
