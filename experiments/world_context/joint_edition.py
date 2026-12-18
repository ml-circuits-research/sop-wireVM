"""Archive each two-part turn and verifier result. Freeze eligibility before model scoring."""
import json,gzip,csv,re
from hashlib import sha256
from collections import Counter,defaultdict
from metrics import ROOT,read,sha,save
from joint_source import folder
from return_edition import base,write_table

destination=base.with_name('editor-joint-language-v1')
source='6e5715aa71538a931a8a925d6af04aa0754801a658156f1a767d2b4b23a8f7a6'
def words(t):return tuple(re.findall(r'[a-z0-9]+',t.casefold()))


def collect(limit=52):
    assert sha(folder/'input.jsonl')==source
    records=[];packets=[];prompts={};seen=set()
    with (folder/'input.jsonl').open() as f:raw=list(map(json.loads,f))
    with gzip.open(base/'turns.csv.gz','rt') as f:
        priors={r['recipe_sha256']:r for r in csv.DictReader(f) if r['resume']=='1'}
    gold={};training=set()
    for part in range(8):
        bank=read(ROOT/f'referents/dev-{part}-8.json')
        assert sha(ROOT/'dev.jsonl')==bank['digest']
        for item in bank['rows']:gold[item['i']]=item['hashes']
    for i in range(limit):
        actor='agy' if i%2 else 'devin-swe2'
        checker='devin-swe2' if i%2 else 'agy'
        v=read(folder/'replay'/f'{i}.json')
        if not i:stamps=v['stamps']
        assert stamps==v['stamps']
        split='train' if i<40 else 'dev'
        pub={}
        for phase,provider in [('write',actor),('check',checker)]:
            a=read(folder/f'{phase}-{provider}'/f'{i}.json')
            assert (a['provider'],a['phase'])==(provider,phase)
            prompt=sha256(a['system'].encode()).hexdigest()
            prompts[prompt]=a['system']
            packets.append(dict(batch=i,split=split,phase=phase,provider=provider,model=a['model'],time=a['at'],
                     prompt_sha256=prompt,request_sha256=a['signature'],replay_sha256=v['signature']))
            pub[phase]=a
        assert pub['write']['keys']==pub['check']['keys'] and len(v['results'])==len(pub['write']['keys'])==20
        for j,r in enumerate(v['results']):
            src=raw[20*i+j]
            key=r['key']
            assert key==src['key']==pub['write']['keys'][j] and key not in seen and src['split']==split
            seen.add(key)
            assert r['text']==pub['write']['answer'][j] and r['prior']>=10 and r['wires']>100
            point=src['point']
            old=src['group'][point]
            if split=='train':
                prior=priors[key]
                assert prior['public_before_sha256']==r['before']
                assert int(prior['point'])==point and int(prior['gap'])==src['gap']
                board=prior['board']
            else:
                with gzip.open(folder/'prefix'/(key+'.gz')) as f:
                    board=json.load(f)['board']
                assert gold[board][point]==r['before']
            verdict=pub['check']['answer'][j]
            if r['status']=='verified':
                assert len(r['checks'])==len(r['sources'])==len(r['shown'].splitlines())==2
                assert all(v[2] in t for v,t in zip(r['checks'],r['shown'].splitlines()))
                assert r['positions']<=256 and r['syntax'] and r['calls']
            decision='candidate' if split=='train' else 'probe'
            if verdict!='yes':decision='peer'
            elif r['status']!='verified':decision=r['status']
            if decision=='candidate':training.add(words(r['text']))
            same=split=='dev' and words(r['text']) in training
            row=dict(batch=i,row=j,recipe_sha256=key,split=split,family=src['family'],source=old['source'],
                  session=old['session'],point=point,board=board,gap=src['gap'],prior_turns=r['prior'],
                  wires=r['wires'],writer=actor,checker=checker,text=r['text'],same_train_words=int(same),
                  verdict=verdict,disposition=decision,replay=r['status'],reason=r.get('reason',''),
                  syntax=r['syntax'],reader_error=r['readerError'],calls=r.get('calls',''),positions=r.get('positions',''),
                  answers=json.dumps(r.get('checks',[])),shown=r.get('shown',''),sources=json.dumps(r.get('sources',[])),
                  public_before_sha256=r['before'],public_after_sha256=r.get('after',''))
            records.append(row)
    assert len({(t['source'],t['session']) for t in records})==len(records)
    assert len({(t['public_before_sha256'],t['syntax']) for t in records})==len(records)
    return records,packets,prompts,stamps


def summary(records):
    report=[]
    for split in ('train','dev'):
        rs=[r for r in records if r['split']==split]
        if not rs:continue
        for col in ('all','family','writer'):
            groups=defaultdict(list)
            for r in rs:groups[r.get(col,'all')].append(r)
            for name,rows in sorted(groups.items()):
                valid=[r for r in rows if r['disposition'] in ('candidate','probe')]
                report.append(dict(split=split,axis=col,value=name,attempts=len(rows),
                    peer_yes=sum(r['verdict']=='yes' for r in rows),syntax_ok=sum(bool(r['syntax']) for r in rows),
                    both_verified=sum(r['replay']=='verified' for r in rows),accepted=len(valid),
                    distinct_text=len({r['text'] for r in valid}),word_sequences=len({words(r['text']) for r in valid}),
                    prior_10_over_100=sum(r['prior_turns']>=10 and r['wires']>100 for r in valid),
                    states=len({r['public_before_sha256'] for r in valid}),
                    dev_same_train_words=sum(r['same_train_words'] for r in valid)))
    return report


def publish():
    rows,packets,prompts,stamps=collect()
    report=summary(rows)
    print(*[r for r in report if r['axis']=='all'])
    destination.mkdir(exist_ok=False)
    hashes={}
    for split in ('train','dev'):
        subset=[row for row in rows if row['split']==split]
        assert len(subset)==(800 if split=='train' else 240)
        assert len({row['family'] for row in subset})==4
        name=split+'.csv.gz'
        hashes[name]=write_table(destination,name,subset[0].keys(),[r.values() for r in subset])
    hashes['packets.csv.gz']=write_table(destination,'packets.csv.gz',packets[0].keys(),[r.values() for r in packets])
    manifest=dict(module=destination.name,status='new follow-ups over known prefixes',parent=base.name,
         parent_sha256=sha(base/'edition.json'),dev_sha256=sha(ROOT/'dev.jsonl'),recipe_file_sha256=source,
         executor=stamps,subscription_cost_usd=None,uncompressed_sha256=hashes,summary=report,prompts=prompts)
    (destination/'edition.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    save('joint-language.csv',report)


if __name__=='__main__':publish()
