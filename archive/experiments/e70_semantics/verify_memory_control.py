"""Reconstruct the matched histories and verify each public E70 source-removal result offline."""
from collections import Counter
import hashlib
import json

from bootstrap import published
from encode import ROOT, panel
from memory_control import ARMS, DOMAIN, OWNERS, fixture, summarize
from wirevm import VM, parse, serialize
from wirevm.reading import Readings
from wirevm.tools import dialogue, session


def verify():
    report = json.loads((ROOT/'memory-control.json').read_text())
    assert hashlib.sha256((ROOT/'memory-control.md').read_bytes()).hexdigest()==report['protocol_sha256']
    frozen = {r['id']:r for r in panel()}
    raw = json.loads((ROOT/'memory.json').read_text())
    prior = {(r['id'],r['owner']):r for r in published('toolVSS/semantic-recall-v1',raw['manifest_sha256'])}
    assert set(prior) == {(sid,owner) for sid in frozen for owner in OWNERS}
    trace = list(published(DOMAIN,report['manifest_sha256']))
    texts = sorted({r[k] for r in frozen.values() for k in
                    ('s0','s1','s2','s3','user_question','assistant_question')})
    reader = Readings('rvss')
    graphs = dict(zip(texts,reader.read(texts),strict=True))
    assert reader.fresh==0 and all(graphs.values())
    counts = Counter()
    absent = {a:Counter() for a in ARMS}
    for r in trace:
        sid,owner,mode = r['id'],r['owner'],r['condition']
        row = frozen[sid]
        lines,values,target,other = fixture(row,owner)
        omission = {'full':'','absent':str(target),'present':str(other)}[mode]
        assert r['omitted']==omission
        kept = [i for i in range(4) if str(i)!=omission]
        request = graphs[row[owner+'_question']]
        header = dialogue.turn(request,2*len(kept),'user')[0]
        query = session.request(parse(request),header)
        claims = {}
        for i,line in enumerate(lines):
            current = {}
            VM(ctxt=current,name='s0').remember(graphs[line])
            index = kept.index(i) if i in kept else 3
            turn,*wires = dialogue.turn(serialize(current.values()),2*index,'user')
            claims[i] = session.claim(wires,turn)
        eligible = bool(query and query[0]==owner and all(
            claims[i] and claims[i]['owner']==owner and claims[i]['positive']
            and claims[i]['value'].lower()==values[i] for i in (target,other)))
        assert int(r['query_and_claims'])==int(eligible)
        for arm in ARMS:
            text = r[arm+'_text']
            evidence = r[arm+'_evidence']
            used = text.rstrip('.!?').lower() in {values[i] for i in kept}
            assert used == bool(int(r[arm+'_value']))
            if mode=='full':
                orig = prior[sid,owner]
                assert (text,evidence)==(orig[arm],orig[arm+'_evidence'])
            supported = False
            if not text.strip():
                kind = 'empty'
            elif evidence.startswith('persona|'):
                kind = 'persona'
            elif not evidence:
                kind = 'uncited'
            else:
                kind = 'session'
                turn,clause,who,field = evidence.split('|')
                matches = [i for i in kept if claims[i] and claims[i]['turn']==turn and claims[i]['clause']==clause]
                source, = matches
                c = claims[source]
                assert (c['owner'],c['field'],c['value']+'.')==(who,field,text)
                assert c['positive'] and who==owner
                supported = source==target and field==row['field'] and text==row[owner+'_value']+'.'
                if mode=='absent':
                    assert source==other and field!=row['field']
            assert kind==r[arm+'_kind']
            ok = (kind not in ('session','empty') and not used) if mode=='absent' else supported
            assert int(r[arm+'_success'])==int(ok)
            if mode=='absent':
                absent[arm][text] += 1
                counts[arm+'_missing_citation'] += int(kind=='session')
    for k,v in summarize(trace).items():
        assert report[k]==v
    print('Verified',len(trace),'paired rows,',len(prior),'original queries.',dict(counts))
    print('Frequent replies on missing evidence', {k:v.most_common(5) for k,v in absent.items()})


if __name__=='__main__':
    verify()
