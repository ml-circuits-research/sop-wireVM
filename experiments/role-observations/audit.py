"""Read-only train and dev role inventory. No inference, updated policy, or held-out data."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib,json,os,subprocess
import numpy as np
from recipes import DEST,batches

HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ['R'])
MODELS=['toolVSS','wireVSS']
LEXICAL=['shippedExact','shipped','exact','full']

def digest(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def load():
    path=DEST/'typed'
    prepared=json.loads((path/'prepared.json').read_text())
    cfg=json.loads((path/'menu.json').read_text())
    assert digest(path/'menu.json')==prepared['menu']
    assert digest(path/'wire.npz')==prepared['arrays']['wire.npz']
    with np.load(path/'wire.npz',allow_pickle=False) as f:d=dict(f)
    assert str(d['digest'])==prepared['dataset']
    m=cfg['catalog']
    g=d.pop('gold')
    select=m['ops'].index('tool.frame-link')
    links=g[g[:,2]==select]
    first=g[np.r_[True,g[:-1,0]!=g[1:,0]]]
    # In this signed release every occurrence is a first decision and each
    # linked turn has exactly one frame-link. Refuse to extrapolate this later.
    assert np.array_equal(links,first[first[:,2]==select])
    assert np.array_equal(links[:,0],np.unique(links[:,0]))
    d['links']=links
    d['menu']=m
    d['slots']={k:3+i for i,k in enumerate(m['slots'][select])}
    d['rowStarts']=d['lens'].cumsum()-d['lens']
    d['positions']=np.flatnonzero(d['dev'])
    print('Verified menu and packed inputs. Reading original reader circuits.',flush=True)
    syntax=set()
    keys=[]
    n=0
    for batch in batches('typed',cfg['stamps'],Counter()):
        for group in batch:
            for row in group:
                if row.get('example')=='context':continue
                assert (row['split']=='dev')==d['dev'][n]
                if first[n,2]==select:
                    syntax.add(row['syntax'])
                    if row['split']=='dev':keys.append(tuple(row[k] for k in ['source','session','turn','text']))
                n+=1
    assert n==len(first)
    assert len(keys)==d['dev'][links[:,0]].sum()
    # The separate process sees only unique syntax circuits in sorted order.
    # Every vm.value receives a lookup, before the target role is inspected.
    print('Building public candidates',len(syntax),flush=True)
    vocab=json.loads(subprocess.check_output(['node',str(HERE/'evidence.mjs')],input=json.dumps(sorted(syntax)).encode()))
    d['meta']=dict(**vocab.pop('meta'),wire=prepared['arrays']['wire.npz'],menu=prepared['menu'])
    return d,{key:dict(rows) for key,rows in vocab.items()},keys

def decoder(d,v):
    classes={h:(typ,{int(k):name for k,name in slots.items()}) for h,(typ,slots) in v['tags'].items()}
    sizes=d['sizes']
    starts=sizes.cumsum()-sizes
    f=d['features']
    positions=v['positions']
    # Read the exact masked input artifacts, keeping only public slot hashes.
    # Validate each reverse lookup of a vm.value by both its 32-bit seed and
    # its independently hashed learned bucket.
    lookup=[None]*len(sizes)
    for w in np.where(np.isin(f[starts,1],list(classes)))[0]:
        start=starts[w]
        typ,slots=classes[f[start,1]]
        values={}
        for r,x,b in f[start+3:start+sizes[w]:2]:
            if r in slots:
                key=slots[r]
                values[key]=x
                if key=='text':values['bucket']=b
        if typ=='vm.evidence':values['count']=(int(sizes[w])-3)//2-1
        lookup[w]=(typ,values)
    return lookup,positions

def observations(d,v):
    lookup,address=decoder(d,v)
    base=len(d['menu']['public'])
    slots=d['slots']
    vocabulary=v['vocabulary']
    kinds=v['kinds']
    for label in d['links']:
        row,k=map(int,label[:2])
        begin=d['rowStarts'][row]
        terms={}
        entity=defaultdict(set)
        facts=defaultdict(set)
        fields=Counter()
        markers=defaultdict(set)
        type_wires=Counter()
        repeats=Counter()
        # The prefix ends before choose. No facts from the current call.
        for at,w in enumerate(d['wire'][begin:begin+k],base):
            symbol=lookup[w]
            if not symbol:continue
            typ,a=symbol
            if typ=='vm.value':
                entry=vocabulary[a['text']]
                assert entry['tag']==a['bucket']
                terms[at]=(entry,address[a['source']])
            elif typ=='vm.evidence':repeats[at]=a['count']
            elif typ=='frames.value-kind':
                literal=address[a['value']]
                type_wires[literal]+=1
                markers[literal].update(v['ids'].get(a['record'],()))
            elif typ=='frames.match':fields[address[a['value']]]+=1
            elif typ=='knowledge.match':fields[address[a['evidence']]]+=1
            elif typ=='dialog.entity' and 'role' in a:entity[at].add(v['names'].get(a['role']))
            elif typ=='frames.role':entity[address[a['subject']]].add(v['names'].get(a['role']))
            elif typ=='dialog.claim':facts[address[a['subject']]].add(kinds.get(a['category']))
        known=defaultdict(set)
        actors=Counter()
        for actor,names in entity.items():
            for name in names:
                if name:
                    actors[name]+=1
                    known[name].update(facts[actor]-{None,'unknown'})
        # Offer possibilities for ALL literals, including irrelevant matches.
        proposals={}
        for at,(term,source) in terms.items():
            existing=known[term['t']]
            proposals[at]=dict(state=existing,visible=markers[at],consensus=term['consensus'],
                **{name:term[name] for name in LEXICAL})
        role=int(label[slots['role']])
        kind=d['menu']['public'][label[slots['kind']]]
        target=next(value for key,_,value in kind['slots'] if key=='name')
        selected,source=terms[role]
        # Only now inspect what the executor actually published. A category
        # returned by frame-link is not input evidence for that decision.
        after=lookup[d['wire'][begin+k+2]]
        assert after[0]=='dialog.subject'
        category=kinds[after[1]['category']]
        yield dict(row=row,split='development' if d['dev'][row] else 'train',term=selected,role=role,
            target=target,returned=category,options=proposals,terms=terms,fields=bool(fields[role]),
            type_wires=bool(type_wires[role]),repeated=repeats[source]>1,
            multiple_actors=actors[selected['t']]>1,
            free=int(d['menu']['positions']-d['lens'][row]),
            same_word=sum(selected['t']==val['t'] for val,_ in terms.values())>1,
            fresh=kind['id'].startswith('fresh.'))

def add(counts,o):
    t=o['target']
    selected=o['role']
    c=counts['observations']
    c['rows']+=1
    c['all_visible_literals']+=len(o['terms'])
    for key in ['fresh','fields','type_wires','same_word','repeated','multiple_actors']:c[key]+=int(o[key])
    c['different_returned_category']+=int(o['returned']!=t)
    c['returned_unknown']+=int(o['returned']=='unknown')
    c['unmapped_noun_sense']+=int(o['term']['unknown']['full'])
    c['supported_only_by_lemma']+=int(t in o['term']['full'] and t not in o['term']['exact'])
    for name,options in o['options'][selected].items():
        b=counts[name]
        offered=[k for k,values in o['options'].items() if values[name]]
        same_kind=[k for k in offered if t in o['options'][k][name]]
        hit=t in options
        b['offered']+=int(bool(options))
        b['hit']+=int(hit)
        b['hit_without_state']+=int(hit and not o['options'][selected]['state'])
        b['hit_without_state_or_marker']+=int(hit and not o['options'][selected]['state'] and not o['type_wires'])
        b['pairs_on_role']+=len(options)
        pairs=sum(len(o['options'][k][name]) for k in offered)
        b['all_pairs']+=pairs
        b['would_exceed_positions']+=int(pairs>o['free'])
        b['singleton']+=int(len(options)==1)
        b['singleton_hit']+=int(len(options)==1 and hit)
        b['multiple_categories']+=int(len(options)>1)
        b['all_offered_literals']+=len(offered)
        b['multiple_literals']+=int(len(offered)>1)
        b['target_alone_at_any_kind']+=int(hit and len(offered)==1)
        b['target_only_literal_of_kind']+=int(hit and len(same_kind)==1)
        b['target_only_pair']+=int(hit and len(offered)==1 and len(options)==1)
        if name in LEXICAL:
            unresolved=o['term']['unknown'][name]
            b['singleton_with_unmapped_sense']+=int(unresolved and len(options)==1)
            b['singleton_without_unmapped_hit']+=int(not unresolved and len(options)==1 and hit)
            b['wrong_singleton_without_unmapped']+=int(not unresolved and len(options)==1 and not hit)
            b['multiple_or_unmapped_if_hit']+=int(hit and (unresolved or len(options)>1))

def model_stats(c,o,r):
    c['rows']+=1
    c['solved']+=int(r['ok'])
    if r['ok']:return
    c['failed']+=1
    first=r['first']
    if not first or first[0]!=0:return
    if first[2] not in ['tool.frame-link.kind','tool.frame-link.role']:return
    arg=first[2].split('.')[-1]
    c[arg+'_first']+=1
    existing=bool(o['options'][o['role']]['state'])
    c[arg+'_already_in_state']+=int(existing)
    if not r['calls'] or r['calls'][0]['type']!='tool.frame-link':return
    got=r['calls'][0]['args'][arg]
    alternative=next((term for term,_ in o['terms'].values() if term['id']==got),None)
    for name in LEXICAL:
        if o['target'] not in o['term'][name]:continue
        discriminates=(got.split('.')[-1] not in o['term'][name] if arg=='kind'
                       else alternative is not None and not alternative[name])
        c[arg+'_'+name+'_contrast']+=int(discriminates)
        c[arg+'_'+name+'_contrast_no_state']+=int(discriminates and not existing)
    possibilities=o['term']['full']
    if o['target'] not in possibilities:return
    c[arg+'_target_supported']+=1
    c[arg+'_target_multi_or_unmapped']+=int(len(possibilities)>1 or o['term']['unknown']['full'])
    if arg=='kind':
        proposed=got.split('.')[-1]
        c['wrong_kind_also_supported']+=int(proposed in possibilities)
        c['wrong_kind_without_support']+=int(proposed not in possibilities)
    else:
        if alternative is None:c['wrong_role_other_origin']+=1
        else:
            c['wrong_role_any_kind']+=int(bool(alternative['full']))
            c['wrong_role_supports_target_kind']+=int(o['target'] in alternative['full'])
            c['wrong_role_no_kind']+=int(not alternative['full'])

def main():
    d,v,keys=load()
    print('Scanning all link targets',len(d['links']),flush=True)
    model={};out={}
    for m in MODELS:
        path=ROOT/(m+'-own.jsonl')
        with path.open() as stream:trace=[r for r in map(json.loads,stream) if r['gold_calls'][0]['type']=='tool.frame-link']
        assert keys==[tuple(r[k] for k in ['source','session','turn','text']) for r in trace]
        model[m]=iter(trace)
        out[m]=defaultdict(Counter)
    groups=defaultdict(lambda:defaultdict(Counter))
    train,dev=Counter(),Counter()
    detail=defaultdict(Counter)
    unique=defaultdict(set)
    pending=[]
    for o in observations(d,v):
        if o['split']=='development':pending.append(o);continue
        add(groups['training'],o)
        train[o['term']['t']]+=1
    for o in pending:
        term=o['term']['t']
        dev[term]+=1
        support='seen' if train[term] else 'unseen'
        add(groups['development'],o)
        add(groups[support],o)
        t=o['target']
        if support=='unseen':
            for name in LEXICAL:
                if t in o['term'][name]:unique[name].add((term,t))
            unique['all'].add((term,t))
        x=detail[(term,t,tuple(o['term']['full']),o['term']['unknown']['full'],tuple(o['term']['exact']))]
        x['count']+=1
        for m in MODELS:
            r=next(model[m])
            first=r['gold_calls'][0]
            assert first['args']['role']==o['term']['id']
            assert first['args']['kind'].split('.')[-1]==t
            state='altered' if r['altered'] else 'same'
            for label in ('all',support,support+'_'+state):model_stats(out[m][label],o,r)
            if state=='same' and not r['ok']:x[m+'_same_state_failed']+=1
    rows=[dict(term=k[0],kind=k[1],full=k[2],unmapped=k[3],exact=k[4],train=train[k[0]],**counts) for k,counts in detail.items()]
    report=dict(metadata=d['meta'],groups=groups,models=out,training_terms=len(train),development_terms=len(dev),
        unseen_distinct_role_kinds={name:len(s) for name,s in unique.items()},
        unseen_terms=len(set(dev)-set(train)),most_frequent_unseen=sorted([x for x in rows if x['train']==0],
          key=lambda x:(-x['count'],x['term']))[:10])
    print(json.dumps(report['groups']['unseen'],indent=2),flush=True)
    (HERE/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
