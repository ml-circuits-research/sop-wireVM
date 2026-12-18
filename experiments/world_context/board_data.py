"""Check the trace joins and publish a recipe, retaining the original supervised rows."""
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from board_source import dest
from metrics import sha,save
from growth_data import write_table


def release():
    raw=(dest/'edits.jsonl').read_bytes().splitlines()
    plans=json.loads((dest/'plans.json').read_bytes())
    cases={sha256(line).hexdigest():json.loads(line) for line in (dest/'requests.jsonl').read_bytes().splitlines()}
    assert len(raw)==44513 and len(plans)==128 and len(cases)==1600
    by_id={}
    for shard in range(4):
        for line in (dest/f'solved-{shard}.jsonl').read_bytes().splitlines():
            b=json.loads(line)
            k=b['k']
            assert k not in by_id and k%4==shard and b['wires']>100
            by_id[k]=b
    assert sorted(by_id)==list(range(len(plans)))
    edits=[];episodes=[];used=set();ids=set()
    text=defaultdict(set)
    lengths=defaultdict(list)
    boards=defaultdict(set)
    counter=Counter()
    def observe(tag,k,m,r):
        assert m[1]<m[2]<=256 and m[3]>=2
        text[tag].add(' '.join(r['text'].casefold().split()))
        lengths[tag].append(m)
        boards[tag].add(k)
    for k in sorted(by_id):
        b=by_id[k]
        last=None
        remain=iter(plans[k])
        for i,(idx,src,sid,action,m,before,after) in enumerate(b['steps']):
            r=json.loads(raw[idx])
            assert r['split']=='train' and (src,sid)==(r['source'],r['session'])
            assert r['turn']=='0' and r['example']!='context'
            if i:assert before==last
            assert before!=after and m[0]==i and m[3]==2
            item=next(remain)
            while item['idx']!=idx:
                assert item['call']['type']=='tool.draw-set'
                item=next(remain)
            assert item['call']['type']==action['type']
            for name,v in action['args'].items():
                if name not in item['labels']:assert v==item['call']['args'][name]
            last=after
            observe('edits',k,m,r)
            counter[action['type']]+=1
            sop='@t1 '+action['type']+''.join(' '+role+'=$'+value for role,value in action['args'].items())
            edits.append([k,i,idx,src,sid,sha256(raw[idx]).hexdigest(),sop,*m,before,after])
        assert all(item['call']['type']=='tool.draw-set' for item in remain)
        assert last not in ids
        ids.add(last)
        for src,sid,digest,records in b['episodes']:
            assert digest not in used and len(records)==len(cases[digest])
            used.add(digest)
            prior=last
            for i,((turn,m,before,after),r) in enumerate(zip(records,cases[digest],strict=True)):
                assert r['split']=='train' and r['example']=='base'
                assert (r['source'],r['session'],r['turn'])==(src,sid,turn)
                assert before==prior and m[0]==len(b['steps'])+i and m[1]>=b['wires']
                prior=after
                observe(src,k,m,r)
                observe('dialogue',k,m,r)
                episodes.append([k,src,sid,turn,digest,*m,before,after])
    assert used==cases.keys()
    tags=[]
    for key,options in lengths.items():
        n=len(options)
        tags.append(dict(group=key,boards=len(boards[key]),requests=n,texts=len(text[key]),
                         both=sum(m[0]>=10 and m[1]>100 for m in options),
                         min_wires=min(m[1] for m in options),max_wires=max(m[1] for m in options),
                         max_positions=max(m[2] for m in options)))
    save('boards.csv',tags)
    out=dest/'editor-board-histories-v1'
    out.mkdir(exist_ok=True)
    end=['prior_turns','wires','positions','decisions','public_before_sha256','public_after_sha256']
    hashes={'edits.csv.gz':write_table(out,'edits.csv.gz',
        ['board','ordinal','donor','source','session','row_sha256','call']+end,edits),
        'targets.csv.gz':write_table(out,'targets.csv.gz',['board','source','session','turn','recipe_sha256']+end,episodes)}
    prefix=Path('../sop-llm-dataset/dataset/assistant/editor-context-v1')
    edition=dict(split='train',source=sha(prefix/'edition.json'),uncompressed_sha256=hashes,
        actions=counter,groups=tags,sessions=len(used),skipped_property_edits=sum(map(len,plans))-len(edits),
        code={k:sha(Path(__file__).with_name(k)) for k in ('board_source.py','board_edits.mjs','board_plan.py',
            'boards.mjs','board_data.py','growth_data.py','pair.mjs','sources.py')})
    (out/'edition.json').write_text(json.dumps(edition,indent=2)+'\n')
    print(counter,tags)


if __name__=='__main__':release()
