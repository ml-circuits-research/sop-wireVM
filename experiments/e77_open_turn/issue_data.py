"""Observed choice turns, reader cache and controlled read-only sessions."""
import os,json,tarfile,random,sys
from collections import Counter,defaultdict
from pathlib import Path
from move_data import moves,source,revision,Readings,publish,published,digest,textdata,SPLITS
from wirevm.corpus import multiline

BASE = Path(__file__).resolve().parent
WORK = Path(os.environ.get('E77','../external-data/wirevm/e77'))
WORK.mkdir(parents=True,exist_ok=True)
FIELDS = ('city','address')
# Selection frames are inputs only. The bot's reply comes from the selected row.
FRAMES = {
    'train': ['The {}.', '{} please.', 'I meant the {}.', 'I choose the {}.', 'The {} one.', 'Actually the {} one.',
              'Option number {}.', 'The {} please.', 'I will take the {}.', 'I would like the {} one.'],
    'dev': ['I want the {}.', 'I meant the {} one.', 'Show me the {} one.', 'The {} choice, please.']}
CONFUSIONS = {
    'train': ['My {} day was great.', 'I was the {} person there.', 'The {} one is terrible.', 'Not the {}.',
              'I miss my {} job.', 'The {} one or another one?', 'My {} name is Jan.', 'Neither.', 'I like neither.',
              'My {} attempt failed.', 'I have a {} question.', 'Where was your {} trip?', 'Thanks.', 'Forget it.'],
    'dev': ['My {} visit was fine.', 'I lost my {} key.', 'I hated the {} one.', 'Not the {} option.',
            'What does the {} one mean?', 'I am the {} child.', 'Both.', 'I changed my mind.']}
NEGATIVES = ['Never mind.', 'I do not want the first one.', 'The first or the second one.', 'My first job was fun.',
             'I lost my second phone.', 'Neither one.', 'Are you sure about the first one?', 'I have a question.',
             'Forget it.', 'I hated the first one.', 'Not the second one.', 'Can we talk about something else?']
ORD = ['first','second']
INTERRUPT = 'Who are you?'


def save(key,header,rows):
    name='toolVSS/issue-'+key+'-v1'
    return dict(domain=name,n=len(rows),sha=publish(name,header.split(),rows))


def load(key):
    meta=json.loads((BASE/'data.json').read_text())[key]
    return list(published(meta['domain'],meta['sha']))


def observed():
    meta = json.loads((BASE.parent/'e37_planning/services.json').read_text())
    assert digest(source.read_bytes())==meta['archive_sha256']
    counts=Counter()
    with tarfile.open(source,'r|gz') as archive:
        for m in archive:
            path=m.name.split('/')
            if len(path)!=3 or path[1] not in SPLITS or not path[2].startswith('dialogues_'):
                continue
            s=path[1]
            for d in json.load(archive.extractfile(m)):
                for j,(left,right) in enumerate(zip(d['turns'],d['turns'][1:]),1):
                    if left['speaker']!='SYSTEM' or right['speaker']!='USER':
                        continue
                    for f in left['frames']:
                        slots=defaultdict(dict)
                        for a in f['actions']:
                            if a['act'] not in ('REQUEST','OFFER'):
                                continue
                            for canonical,surface in zip(a.get('canonical_values') or a['values'],a['values'],strict=True):
                                start=left['utterance'].casefold().find(surface.casefold())
                                slots[a['slot']][canonical.casefold()]=(start,surface)
                        for slot,items in slots.items():
                            if len(items)<2:
                                continue
                            starts=[i for i,_ in items.values()]
                            if min(starts)<0 or len(set(starts))!=len(starts):
                                counts[s+'-no-order']+=1
                                continue
                            ordered=sorted(items,key=lambda k:items[k][0])
                            names=[items[k][1] for k in ordered]
                            gold={ordered.index(v.casefold()) for frame in right['frames'] if frame['service']==f['service']
                                  for a in frame['actions'] if a['act'] in ('SELECT','INFORM') and a['slot']==slot
                                  for v in (a.get('canonical_values') or a['values']) if v.casefold() in items}
                            target=next(iter(gold)) if len(gold)==1 else -1
                            counts[s+'-ambiguous']+=len(gold)>1
                            text=' '.join(right['utterance'].split())
                            assert all('|' not in name for name in names)
                            yield s,[d['dialogue_id'],j,f['service'],slot,moves(left),'|'.join(names),text,target]
    meta=dict(archive=meta['archive_sha256'],revision=revision,exclusions=counts)
    (BASE/'source.json').write_text(json.dumps(meta,indent=2)+'\n')


def controls(split):
    rows=set()
    for idx,ord_ in enumerate(ORD):
        for t in FRAMES[split]:
            pos=str(idx+1) if 'number' in t else ord_
            rows.add((t.format(pos),idx))
        for t in CONFUSIONS[split]:
            rows.add((t.format(ord_),-1))
    return sorted(rows)


def examples(rows,queries):
    keys=list(rows)
    random.Random(2001).shuffle(keys)
    test=keys[-100:]
    for i,k in enumerate(test):
        other=next(x for x in test[i+1:]+test[:i] if all(rows[k][f]!=rows[x][f] for f in (*FIELDS,'name')))
        left,right=(k,other) if (i//2)%2==0 else (other,k)
        ix=int(left!=k)
        req=FIELDS[i%2]
        alt=FIELDS[1-i%2]
        # The corrected item has the opposite visible field.
        show=req if (i//4)%2==0 else alt
        q=[q for q in queries if req in q][(i//8)%4]
        for kind,reply in [('position','The '+ORD[ix]+' option, please.'),('name',rows[k]['name']+'.')]:
            yield [i,kind,left,right,show,req,q,reply,'Actually, I meant the '+ORD[1-ix]+' one.',
                   'And the '+alt+'?',k,other]


def collect():
    raw=(WORK.parent/'e41/fixtures.json').read_bytes()
    assert digest(raw)==json.loads((BASE.parent/'e41_route/fixtures.json').read_text())['sha256']
    d=json.loads(raw)
    rows={f'k.{i}':r for i,r in enumerate(d['catalog'])}
    exp=list(examples(rows,d['query']))
    out={}
    out['catalog']=save('catalog','key name city address',[[k,r['name'],r['city'],r['address']] for k,r in rows.items()])
    out['panel']=save('panel','case kind left right visible field request answer correction follow first second',exp)
    natural=defaultdict(list)
    for split,r in observed():
        natural[split].append(r)
    ts=set(NEGATIVES+[INTERRUPT,'The first one.','The second one.','Forget it.','What is the city?'])
    ts.update(t for row in exp for t in row[6:10])
    for split in SPLITS:
        out[split]=save(split,'dialogue turn service slot previous choices utterance target',sorted(natural[split]))
        ts.update(row[-2] for row in natural[split])
        if split!='test':
            frames=controls(split)
            out[split+'-frames']=save(split+'-frames','utterance target',frames)
            ts.update(t for t,_ in frames)
    texts=sorted({s for t in ts for s in textdata.sentences(t)} | set(d['outputs']))
    reader=Readings('rvss')
    print('reading',len(texts),'new',sum(t not in reader.known for t in texts),flush=True)
    graphs=reader.read(texts,jobs=12,chunk=80)
    assert all(reader.known[t]==g for t,g in d['outputs'].items())
    out['syntax']=save('syntax','utterance syntax',[[t,(g or '').replace('\n',' ')] for t,g in zip(texts,graphs,strict=True)])
    out.update(reader=reader.cache_key,unread=graphs.count(None))
    (BASE/'data.json').write_text(json.dumps(out,indent=2)+'\n')
    print({k:v['n'] if isinstance(v,dict) else v for k,v in out.items()})


def syntax():
    return {r['utterance']:multiline(r['syntax']) if r['syntax'] else None for r in load('syntax')}


if __name__=='__main__':
    collect()
