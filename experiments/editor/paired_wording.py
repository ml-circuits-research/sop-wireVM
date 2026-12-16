"""Change phrasing only. Neither this control nor the test version enters training."""
from collections import defaultdict,Counter
import gzip,sys
from shared import *
from revision_clients import examples
import revision

def build():
    assert V2
    a={row.uid:row for row in examples() if row.split=='test'}
    b={row.uid:row for row in examples(familiar_test=True) if row.split=='test'}
    assert a.keys()==b.keys()
    rows=[]
    for ep in episodes(('test',)):
        if not ep[0]['source'].startswith('studio-'):continue
        k=ep[0]['session']
        original,other=a[k],b[k]
        assert [r['text'] for r in ep]==[t[0] for t in original.turns]
        assert original.scene==other.scene
        assert [t[1:] for t in original.turns]==[t[1:] for t in other.turns]
        rows.append((ep,other))
    revision.reader=Readings('rvss')
    assert revision.reader.cache_key==specification()['reader']
    print('paired sessions',len(rows),flush=True)
    revision.reader.read([turn[0] for _,case in rows for turn in case.turns],jobs=2,chunk=1600)
    accepted=[]
    excluded=Counter()
    for ep,case in rows:
        variant=revision.execute(case)
        if isinstance(variant,str):
            excluded[case.domain+'.'+variant.split(':')[0]]+=len(ep)
            continue
        for r,s in zip(ep,variant,strict=True):
            assert all(r[k]==s[k] for k in ('source','session','turn','calls','response','state','state_sha256','svg_sha256'))
        accepted.append((ep,variant))
    assert sum(len(ep) for ep,_ in accepted)+sum(excluded.values())==5076
    payload=dict(dataset=fingerprint(),excluded=dict(excluded),pairs=accepted)
    (WORK/'paired-wording.json.gz').write_bytes(gzip.compress(json.dumps(payload).encode(),mtime=0))
    print('kept',len(accepted),'sessions','excluded turns',dict(excluded))

def measure(mode,device):
    from compare import run,Gemma,Wires,totals
    data=json.loads(gzip.decompress((WORK/'paired-wording.json.gz').read_bytes()))
    assert data['dataset']==fingerprint()
    m=Gemma() if mode=='toolLLM' else Wires(mode,device)
    result=dict(model=mode,dataset=fingerprint(),excluded=data['excluded'],device=device)
    keys=('success','first_tool','tool_sequence','tool_arguments','board','complete')
    for side,name in enumerate(['held_out','familiar']):
        groups=[pair[side] for pair in data['pairs']]
        traces,seconds=run(m,'test',64 if mode=='toolLLM' else 96,paired_groups=groups)
        def summarize(sub):
            return {k:v for k,v in totals(sub).items() if k in keys}
        result[name]=dict(all=summarize(traces))
        for src in sorted({r['source'] for r in traces}):
            subset=[r for r in traces if r['source']==src]
            result[name][src]=summarize(subset)
            if src=='studio-sessions':
                result[name]['intro']=summarize(r for r in subset if r['turn']=='0')
            if src=='studio-layouts':
                result[name]['all_nodes']=summarize(r for r in subset if 'tool.draw-all ' in r['target'])
        print(mode,name,result[name]['all'])
    path=SPEC.parent/'comparison'/(mode+'-wording.json')
    path.write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    if sys.argv[1]=='prepare':build()
    else:measure(*sys.argv[1:])
