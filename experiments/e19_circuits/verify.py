"""Verify source, speaker and exposure counts before training."""
import json,sys
from collections import Counter
import numpy as np
from cache import names,social,folder,root,previous,write,rows

def verify(dim):
    meta=json.loads((root/f'cache-{dim}.json').read_text())
    before=json.loads((previous/'volume.json').read_text())
    practice=json.loads((previous/'batches.json').read_text())['totals']
    # E11/E16 labelled every non-user turn. E19 scores assistant turns only.
    system_context=Counter()
    for _,seq in rows("smoltalk-spacy-v1"):
        for turn in seq:
            if turn['role']!='system':continue
            system_context['turns']+=1
            system_context['circuits']+=len(turn['circuits'])
            system_context['wires']+=sum(s.count('\n')+1 for s in turn['circuits'])
    report={'system_context':system_context}
    for stage,keys,ref in [('10',names[:40],before['10']),('22',names[:88],before['22']),
                          ('39',names,before['39']),('selected',['selected'],practice['responses']),
                          ('practice',social,practice['practice'])]:
        total=Counter()
        bins=Counter()
        max_turns=system=0
        for name in keys:
            m=meta[name]
            total.update(m['stats'])
            bins.update(m['lengths'])
            with np.load((folder(dim)/name).with_suffix('.npz')) as f:
                max_turns=max(max_turns,int(np.diff(f['offsets']).max()))
                system+=int((f['roles']==2).sum())
                assert int((f['roles']==1).sum())==m['stats']['target_turns']
        delta=system_context if 'smoltalk-spacy-v1' in keys else Counter()
        assert system==delta['turns']
        for k in ('items','wires','circuits','target_wires','target_circuits'):
            adjustment=delta[k[7:]] if k.startswith('target_') else 0
            assert total[k]+adjustment==ref[k],(stage,k,total[k],adjustment,ref[k])
        assert max_turns<=128 and sum(bins.values())==total['target_turns']
        report[stage]=dict(counts=total,max_turns=max_turns,system=system,target_lengths=bins)
        print(stage,total['wires'],total['target_turns'],max_turns,system,flush=True)
    write(root/f'exposure-{dim}.json',report)

if __name__=='__main__':verify(int(sys.argv[1]))
