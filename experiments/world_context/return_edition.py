"""Publish the full train-only review queue, including failed readings and declined suggestions."""
import csv,gzip,json,sys,re
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
from metrics import ROOT,read,sha,save
from growth_data import write_table

cache=ROOT/'return-language'
base=Path('../sop-llm-dataset/dataset/assistant/editor-interleaved-v1')
destination=base.with_name('editor-return-language-v1')
count=48


def assemble(limit=count):
    records=[]
    providers=[]
    seen=set()
    prompts={}
    with gzip.open(base/'turns.csv.gz','rt') as f:
        index={r['recipe_sha256']:r for r in csv.DictReader(f) if r['resume']=='1'}
    assert len(index)==6027
    with (ROOT/'detours/sources.jsonl').open() as f:
        source=[json.loads(line) for line in f]
    assert [s['key'] for s in source]==list(index)
    for b in range(limit):
        verified=read(cache/'replay'/f'{b}.json')
        if not b:stamps=verified['stamps']
        assert verified['stamps']==stamps
        pair=['devin-swe2','agy'][::(-1 if b%2 else 1)]
        packets=[]
        for phase,p in zip(['write','check'],pair,strict=True):
            packet=read(cache/f'{phase}-{p}'/f'{b}.json')
            assert packet['phase']==phase and packet['provider']==p
            prompt=sha256(packet['system'].encode()).hexdigest()
            prompts[prompt]=packet['system']
            providers.append(dict(batch=b,phase=phase,provider=p,model=packet['model'],time=packet['at'],
                 prompt_sha256=prompt,request_sha256=packet['signature'],replay_sha256=verified['signature']))
            packets.append(packet)
        a,c=packets
        assert a['keys']==c['keys'] and len(verified['results'])==len(a['keys'])==32
        for j,r in enumerate(verified['results']):
            key=r['key']
            assert key==a['keys'][j] and key not in seen
            seen.add(key)
            assert r['text']==a['answer'][j] and r['vote']==c['answer'][j]
            s=source[32*b+j]
            assert s['key']==key and all(t['split']=='train' for t in s['group'])
            assert s['group'][s['point']]['text']==r['original']
            ref=index[key]
            for k,other in [('prior','prior_turns'),('wires','wires'),('before','public_before_sha256'),
                            ('after','public_after_sha256'),('expected','response_sha256'),('family','family')]:
                assert str(r[k])==ref[other],(key,k)
            assert r['prior']>=10 and r['wires']>100
            if r['status'] in ('verified','window'):
                assert r['calls'] and r['syntax'] and sha256(r['response'].encode()).hexdigest()==r['expected']
                assert (r['positions']<=256)==(r['status']=='verified')
            records.append(dict(batch=b,row=j,recipe_sha256=key,split='train',family=r['family'],
                source=ref['source'],session=ref['session'],turn=ref['turn'],gap=ref['gap'],
                prior_turns=r['prior'],wires=r['wires'],writer=pair[0],checker=pair[1],original=r['original'],
                text=r['text'],verdict=r['vote'],replay=r['status'],reason=r.get('reason',''),
                syntax=r['syntax'],reader_error=r['readerError'],calls=r.get('calls',''),
                positions=r.get('positions',''),response=r.get('response',''),public_before_sha256=r['before'],
                public_after_sha256=r['after'],expected_response_sha256=r['expected'],unchanged=int(r['duplicate'])))
    # One target per observable input. Quarantine conflicting programs.
    def visible(t):return (t['public_before_sha256'],t['syntax'])
    def eligible(t):return t['replay']=='verified' and t['verdict']=='yes' and not t['unchanged']
    choices=defaultdict(set)
    for r in records:
        if eligible(r):choices[visible(r)].add(r['calls'])
    kept=set()
    for r in records:
        k=visible(r)
        reason='candidate'
        if not eligible(r):reason='peer' if r['verdict']!='yes' else 'original' if r['unchanged'] else r['replay']
        elif len(choices[k])>1:reason='conflict'
        elif k in kept:reason='duplicate'
        else:kept.add(k)
        r['disposition']=reason
    return records,providers,prompts,stamps


def summary(rows):
    def plain(t):return ' '.join(t.lower().split())
    def words(t):return tuple(re.findall(r"[a-z0-9]+",t.casefold()))
    def stats(group):
        kept=[r for r in group if r['disposition']=='candidate']
        return dict(attempts=len(group),prior_10_and_over_100=sum(r['prior_turns']>=10 and r['wires']>100 for r in group),
            peer_yes=sum(r['verdict']=='yes' for r in group),valid_syntax=sum(bool(r['syntax']) for r in group),
            replay_ok=sum(r['replay']=='verified' for r in group),candidates=len(kept),
            original_texts=len({plain(r['original']) for r in kept}),new_texts=len({plain(r['text']) for r in kept}),
            word_sequences=len({words(r['text']) for r in kept}),
            only_punctuation=sum(words(r['text'])==words(r['original']) for r in kept),
            before_states=len({r['public_before_sha256'] for r in kept}))
    results=[]
    for column in ('all','family','writer','gap'):
        groups=defaultdict(list)
        for row in rows:groups[row.get(column,'all')].append(row)
        for value,items in sorted(groups.items()):results.append(dict(axis=column,value=value,**stats(items)))
    return results


def publish():
    records,providers,prompts,stamps=assemble()
    data=summary(records)
    print(data[0])
    destination.mkdir(exist_ok=False)
    hashes={}
    for name,rows in [('turns.csv.gz',records),('packets.csv.gz',providers)]:
        hashes[name]=write_table(destination,name,rows[0].keys(),[r.values() for r in rows])
    manifest=dict(split='train',status='offline candidates only',module=destination.name,source=base.name,
        parent_sha256=sha(base/'edition.json'),recipe_file_sha256=sha(ROOT/'detours/sources.jsonl'),
        uncompressed_sha256=hashes,executor=stamps,subscription_cost_usd=None,summary=data,
        dispositions=Counter(r['disposition'] for r in records),replay=Counter(r['replay'] for r in records),prompts=prompts)
    (destination/'edition.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    save('return-language.csv',data)


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]:print(summary(assemble(int(sys.argv[1]))[0])[0])
    else:publish()
