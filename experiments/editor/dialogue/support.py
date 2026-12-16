"""Independent frozen wording. Repeat each question with and without its supporting statement."""
from shared import *
from grounding import evidence
from collections import defaultdict
import sys

PANEL='toolVSS/semantic-memory-v1'
STAMP='dd602bf23fbeccbc89d301424897eb967635878e6aa9941799ee703d91d04777'
DEST=SPEC.parent/'transfer'
OWNERS=('user','assistant')


def panel():
    manifest=gzip.decompress((DATA/PANEL/'manifest.csv.gz').read_bytes())
    assert sha256(manifest).hexdigest()==STAMP
    for part in csv.DictReader(io.StringIO(manifest.decode())):
        payload=gzip.decompress((DATA/PANEL/part['part']).read_bytes())
        assert sha256(payload).hexdigest()==part['sha256_uncompressed']
        yield from csv.DictReader(io.StringIO(payload.decode()))


def prepare():
    from publish import publish
    texts=sorted({row[k] for row in panel() for k in ('s0','s1','s2','s3','user_question','assistant_question')})
    reader=Readings('rvss')
    batch=reader.read(texts,jobs=4)
    primary=dict(zip(texts,batch,strict=True))
    missing=[t for t in texts if not primary[t]]
    alternate=Readings('brainvss') if missing else None
    backup=dict(zip(missing,alternate.read(missing),strict=True)) if missing else {}
    rows=[]
    for t in texts:
        raw=primary[t] or backup[t]
        syntax=' || '.join(single(parse(p)) for p in raw.split(' || ')) if raw else ''
        rows.append([t,reader.cache_key if primary[t] else alternate.cache_key,syntax,'' if primary[t] else reader.cache_key])
    module='assistant/editor-dialogue-v1/support-eval'
    seal=publish(module,['text','reader','syntax','missing_primary'],rows)
    seen={normalized(r['text']) for ep in episodes(('train',)) for r in ep}
    meta=dict(panel=PANEL,sha256=STAMP,module=module,manifest=seal,texts=len(texts),
              missing=missing,training_overlap=sum(normalized(t) in seen for t in texts))
    (DEST/'support-inputs.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta,flush=True)


def run(mode,lexicon=False):
    from play import Wires,Gemma,Request
    meta=json.loads((DEST/'support-inputs.json').read_text())
    assert digest((Path('dataset')/meta['module']/'manifest.csv').read_text())==meta['manifest']
    texts={row['text']:row['syntax'] for row in records(meta['module'])}
    assert len(texts)==meta['texts'] and all(texts.values())
    tasks=[]
    for row in panel():
        for owner in OWNERS:
            for removed in (False,True):
                pos=int(row[owner+'_turn'])
                statements=tuple(row['s'+str(j)] for j in range(4) if not removed or j!=pos)
                tasks.append((row,owner,removed,statements))
    assert len(tasks)==3072
    model=Gemma() if mode=='toolLLM' else Wires(mode,'cuda')
    def predict(requests):
        for i in range(0,len(requests),48):
            yield from model.run(requests[i:i+48])
    # Reuse a history only for exactly equal public inputs. No other question enters it.
    initial=Canvas.initial([('Client','blue'),('Cache','grey')])
    start=Session.start(initial)
    label=mode
    if lexicon:
        from wirevm.tools.role_types import from_wordnet
        types=from_wordnet(Path(os.getenv('WIREVM_WORDNET','../sop-knowledge-worlds/sources/wordnet/raw/wordnet31')))
        start=replace(start,role_types=types)
        label+='-lexicon'
    branches={(): (start,{},[])}
    for n in range(1,5):
        keys=sorted({seq[:n] for _,_,_,seq in tasks if len(seq)>=n})
        requests=[]
        for seq in keys:
            s,_,_=branches[seq[:-1]]
            t=seq[-1]
            requests.append(Request(s,t,texts[t]))
        for seq,y in zip(keys,predict(requests),strict=True):
            prev,origins,lines=branches[seq[:-1]]
            # A refused step can leave the turn index unchanged. Only a committed step is a source.
            origins=dict(origins)
            if y.session.index!=prev.index:origins[prev.index]=n-1
            branches[seq]=(y.session,origins,
                           [*lines,dict(text=seq[-1],response=y.response,error=y.error,calls=y.raw or single(y.calls))])
    requests=[]
    for row,owner,removed,seq in tasks:
        s,_,_=branches[seq]
        question=row[owner+'_question']
        requests.append(Request(s,question,texts[question]))
    totals=defaultdict(Counter)
    outcomes={}
    trace=[]
    for (row,owner,removed,seq),out in zip(tasks,predict(requests),strict=True):
        before,origins,lines=branches[seq]
        target=owner+'/'+row['field']
        name=row[owner+'_value']
        stored=before.world.current().get((target,'name'))
        got=evidence(out.events)
        named=bool(got and got[2] in ('known','yes','no'))
        stale=before.scene!=out.session.scene or before.world.journal!=out.session.world.journal
        known=bool(stored and stored.positive and stored.value.casefold()==name.casefold() and
                   origins.get(stored.turn)==int(row[owner+'_turn']))
        text_ok=normalized(out.response)==normalized(name)
        grounded=bool(not removed and known and text_ok and not stale and got and
                       got[:4]==(target,'name','known',name.casefold()) and int(got[-1])==stored.turn)
        counts=Counter()
        if removed:
            counts.update(removed=1,unsupported_after_removal=int(named),
                          explicit_unknown=int(bool(got and got[2]=='unknown' and not stale)),
                          refused_after_removal=int(bool(out.error)))
        else:
            counts.update(questions=1,stored=int(known),name_matches=int(text_ok),supported=int(grounded),
                          wrong_factual=int(named and not grounded),refused=int(bool(out.error)))
            outcomes[row['id'],owner]=grounded
        counts.update(changed_on_question=int(stale))
        for group in ('all',owner,'inverted-'+row['inverted'],'alias-'+row['synonym'],
                      'inverted-'+row['inverted']+'-alias-'+row['synonym']):
            totals[group].update(counts)
        trace.append(dict(id=row['id'],owner=owner,removed=removed,history=lines,question=row[owner+'_question'],
                         response=out.response,program=out.raw or single(out.calls),error=out.error,evidence=got,counts=counts))
    summary=dict(dataset=fingerprint(),panel=STAMP,model=mode,metrics=totals,
                 both=sum(all(outcomes[row['id'],k] for k in OWNERS) for row in panel()),pairs=768)
    if lexicon:summary['lexicon']=digest(json.dumps(dict(types),sort_keys=True))
    with gzip.open(WORK/(label+'-support.json.gz'),'wt') as f:json.dump(trace,f)
    (DEST/(label+'-support.json')).write_text(json.dumps(summary,indent=2)+'\n')
    print(mode,totals['all'],summary['both'],flush=True)


if __name__=='__main__':
    assert DIALOGUE
    if sys.argv[1]=='prepare':prepare()
    else:run(sys.argv[1],'--lexicon' in sys.argv)
