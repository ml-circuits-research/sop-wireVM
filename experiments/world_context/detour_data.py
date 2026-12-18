"""Publish replay recipes with lineage for each individual training request."""
from collections import Counter,defaultdict
import json
from hashlib import sha256
from pathlib import Path
from metrics import read,sha,save
from detour_source import folder,base,module,cases,gaps
from growth_data import write_table


def assemble():
    groups={r['key']:r for r in map(json.loads,(folder/'sources.jsonl').open())}
    plans=read(folder/'boards.json')
    assert len(groups)==6027 and len(plans)==128
    with (base/'edits.jsonl').open() as f:edits=[json.loads(x) for x in f]
    answer={}
    for part in range(6):
        for line in (folder/f'replay-{part}.jsonl').open():
            r=json.loads(line)
            key=r['key']
            assert key not in answer and groups[key]['board']%6==part
            answer[key]=r['steps']
    assert groups.keys()==answer.keys()
    records=[]
    categories=defaultdict(list)
    signatures=defaultdict(set)
    contexts=Counter()
    operation_counts=Counter()
    for key,s in groups.items():
        g=s['group']
        k,n,p=s['board'],s['gap'],s['point']
        b=plans[str(k)]
        cut=len(b)-n
        route=[('dialog',i) for i in range(p)]+[('edit',i) for i in range(cut,len(b))]
        route.extend(('dialog',i) for i in range(p,len(g)))
        assert n in gaps and s['family'] in cases
        start=b[cut]['public_before_sha256']
        for j,((kind,i),row) in enumerate(zip(route,answer[key],strict=True)):
            step,which,prior,wires,length,before,after,response=row
            assert step==kind and i==which and prior==cut+j and before==start
            assert prior>=10 and 100<wires<length<=256
            start=after
            if kind=='edit':
                src=edits[int(b[i]['donor'])]
                call=b[i]['call']
                assert src['source']==b[i]['source'] and src['session']==b[i]['session']
            else:
                src=g[i]
                call=src['calls']
            assert src['split']=='train' and src['example']!='context'
            resume=kind=='dialog' and i==p
            if resume:
                assert call.split()[1]==('tool.dialog-pick' if s['family']=='ambiguity' else 'tool.dialog-resolve')
            photo=sha256(json.dumps([before,src['text'],src['syntax']]).encode()).hexdigest()
            signatures[photo].add((call,after,response))
            contexts[photo]+=1
            operation_counts[call.split()[1]]+=1
            records.append([key,s['family'],k,cut,n,p,j,kind,i,int(resume),src['source'],src['session'],
                            src['turn'],prior,wires,length,before,after,response])
            categories['all'].append((key,src,wires,length,k,before,photo))
            categories[kind].append(categories['all'][-1])
            if resume:
                for cat in ['resume',s['family'],'gap-'+str(n)]:
                    categories[cat].append(categories['all'][-1])
    conflicts=[k for k,values in signatures.items() if len(values)>1]
    assert not conflicts,('Conflicting labels require review',len(conflicts))
    stats=[]
    for cat,rows in sorted(categories.items()):
        texts={' '.join(r['text'].casefold().split()) for _,r,*_ in rows}
        stats.append(dict(case=cat,requests=len(rows),recipes=len({r[0] for r in rows}),
                         sources=len({(r[1]['source'],r[1]['session']) for r in rows}),
                         texts=len(texts),boards=len({r[4] for r in rows}),worlds=len({r[5] for r in rows}),
                         inputs=len({r[6] for r in rows}),min_wires=min(r[2] for r in rows),
                         max_wires=max(r[2] for r in rows),max_positions=max(r[3] for r in rows)))
    assert len(categories['resume'])==len(groups)
    out=folder/'editor-interleaved-v1'
    out.mkdir(exist_ok=True)
    header=['recipe_sha256','family','board','cut','gap','point','step','kind','origin','resume','source',
            'session','turn','prior_turns','wires','positions','public_before_sha256','public_after_sha256','response_sha256']
    digest=write_table(out,'turns.csv.gz',header,records)
    edition=dict(split='train',parent={module.name:sha(module/'edition.json')},
            uncompressed_sha256={'turns.csv.gz':digest},source=sha(folder/'sources.jsonl'),
            recipes=len(groups),requests=len(records),distinct_inputs=len(contexts),
            repeated_presentations=sum(n-1 for n in contexts.values()),conflicting_inputs=len(conflicts),
            first_source_operation=operation_counts,groups=stats,
            code={p:sha(Path(__file__).with_name(p)) for p in
                  ('detour_source.py','detours.mjs','detour_data.py','pair.mjs','growth_data.py')})
    (out/'edition.json').write_text(json.dumps(edition,indent=2)+'\n')
    save('detours.csv',stats)
    print(len(groups),len(records),len(contexts),operation_counts)


if __name__=='__main__':assemble()
