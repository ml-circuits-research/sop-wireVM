"""Dialogue diagnostics. Lexical overlap, repetition and tone coverage are not correctness."""
from collections import Counter,defaultdict
import json,math,csv,sys,re,subprocess
from panel import soda,sessions,work,root,norm,corpus
from wirevm.sop import parse

def validate(rows):
    script="""import {readFileSync} from 'node:fs'
globalThis.fetch=async u=>{if(u.protocol!=='file:')throw Error('local only');return new Response(readFileSync(u))}
const {validateSyntax}=await import('./docs/build/nlu/soplang-nlu.mjs')
const items=JSON.parse(readFileSync(0,'utf8'))
console.log(JSON.stringify(items.map(r=>r.circuits.length>0&&r.circuits.length===r.sentences.length&&r.circuits.every((s,i)=>validateSyntax(r.sentences[i],s).valid))))"""
    out=subprocess.check_output(['node','--input-type=module','-e',script],cwd=root.parents[2]/'nlu-demo',input=json.dumps(rows).encode())
    return json.loads(out)
def ratio(x,n):return round(x/n,5) if n else None
def literals(r):return Counter(norm(v) for c in r['circuits'] for w in parse(c) for _,v in w.strings())
def signature(r):
    return tuple(tuple((w.type,tuple((k,t) for k,t,_ in w.slots)) for w in parse(c)) for c in r['circuits'])
def quality(batch,df,n,check=True):
    def details(s):return {w for w in norm(s).split() if df[w]/n<.01}
    def grams(s):
        w=norm(s).split()
        return list(zip(w,w[1:]))
    answers=[];pairs=[];types=set()
    count=Counter()
    records=[]
    for users,outputs in batch:
        prior=set();said=set();seen=set();prev_q=False
        for j,(u,r) in enumerate(zip(users,outputs,strict=True)):
            ask=u['text']
            reply=r['text']
            y=norm(reply)
            a,b=details(ask),details(reply)
            ygrams=grams(reply)
            question='?' in reply
            sentences=[norm(s) for s in r['sentences']]
            records.append(r)
            if y:
                answers.append(y)
                pairs.extend(ygrams)
                types.add(signature(r))
            if j:
                count.update(follow=1,adjacent=int(bool(y) and y==last),repeat=int(bool(y) and y in seen),
                             repeat_sentence=int(any(s in said for s in sentences if s)),questions_in_row=int(prev_q and question))
                if a-prior:
                    count.update(new_input=1,only_old=int(bool((b&prior)-a) and not (b&a)),
                                 new_detail=int(bool(b&(a-prior))))
            if a:
                count.update(eligible=1,anchor=int(bool(a&b)),anchor_without_echo=int(bool(a&b) and y!=norm(ask)))
            count.update(total=1,empty=int(not y),incomplete=int(r['status']!='complete'),question=int(question),
                         echo=int(bool(y) and y==norm(ask)),self_repeat=int(len(set(sentences))<len(sentences)),
                         words=len(y.split()),wire_count=sum(c.count('\n')+1 for c in r['circuits']),
                         single=int(len(y.split())==1),repeated_bigram=int(len(set(ygrams))<len(ygrams)),
                         trimmed=int(r['trimmed']>0),drift=int(r['drift']>0))
            last=y
            prev_q=question
            seen.add(y);said.update(sentences);prior.update(a)
    counts=Counter(answers)
    total=count['total']
    metrics={k:ratio(count[k],total) for k in ('empty','incomplete','question','echo','self_repeat','words','wire_count','single','repeated_bigram','trimmed','drift')}
    metrics.update({k:ratio(count[k],count['follow']) for k in ('adjacent','repeat','repeat_sentence','questions_in_row')})
    metrics.update({k:ratio(count[k],count['eligible']) for k in ('anchor','anchor_without_echo')})
    metrics.update({k:ratio(count[k],count['new_input']) for k in ('new_detail','only_old')})
    metrics.update(distinct_replies=ratio(len(counts),total),distinct_bigram=ratio(len(set(pairs)),len(pairs)),
                   distinct_shapes=ratio(len(types),total),top10=ratio(sum(c for _,c in counts.most_common(10)),len(answers)),
                   syntax_valid=ratio(sum(validate(records)),total) if check else None)
    return dict(denominators={k:count[k] for k in ('total','follow','eligible','new_input')},metrics=metrics)
def prepare():
    rows=soda()
    df=Counter()
    for _,_,ts in rows[:1024]:
        for t in ts:df.update(set(norm(t['text']).split()))
    return rows,df,6144
def human(rows,df,n):
    def actual(t):
        return dict(t,sentences=t['texts'],trimmed=0,status='complete',drift=0)
    batch=[(ts[::2],[actual(t) for t in ts[1::2]]) for _,_,ts in rows[1024:1536]]
    result=quality(batch,df,n,False)
    for k in ('drift','incomplete','trimmed','syntax_valid'):result['metrics'].pop(k)
    return result
def grade(tag,items,df,n):
    outputs=json.loads((work/(tag+'-free.json')).read_text())
    checks={uid:ts[-1] for d in ('paired-polarity','paired-recall') for uid,s,ts in corpus.load(d) if s=='test'}
    with (root.parent/'e14_pairs/tone.csv').open() as f:tones={norm(r['response']):r['tone'] for r in csv.DictReader(f)}
    tones.update({norm('That sounds difficult. I am here to listen.'):'bad',norm('Oh no! What happened?'):'bad',
                  norm('That sounds frustrating. Are you okay?'):'bad',norm('That sounds great! Tell me more.'):'good',
                  norm('I am happy for you.'):'good',norm('I am sorry to hear that. What happened?'):'bad'})
    by=defaultdict(list)
    recall=[];polarity=[]
    for (domain,uid,users),(label,key,answers) in zip(items,outputs,strict=True):
        assert (domain,uid)==(label,key)
        if domain=='paired-recall':
            expected=norm(checks[uid]['text'])
            recall.append((norm(answers[-1]['text'])==expected,expected in norm(users[-1]['text']).split()))
        elif domain=='paired-polarity':
            truth=tones[norm(checks[uid]['text'])]
            assert truth in ('good','bad')
            reply=norm(answers[-1]['text'])
            polarity.append((truth,tones.get(reply,'unknown'),reply))
        elif domain=='social':
            group=[]
            for u,y in zip(users,answers,strict=True):
                if u['group']!='social':group=[]
                else:
                    if not group:
                        group=([],[])
                        by[domain].append(group)
                    group[0].append(u)
                    group[1].append(y)
        else:by[domain].append((users,answers))
    result={d:quality(rows,df,n) for d,rows in by.items()}
    known=[(a,b) for a,b,_ in polarity if b in ('good','bad')]
    for x,y in zip(polarity[::2],polarity[1::2]):assert x[0]!=y[0]
    result['contrast']=dict(recall_n=len(recall),exact=sum(x for x,_ in recall),
        both=sum(x[0] and y[0] for x,y in zip(recall[::2],recall[1::2])),
        prior_correct=sum(x and not y for x,y in recall),prior_n=sum(not y for _,y in recall),
        current_correct=sum(x and y for x,y in recall),current_n=sum(y for _,y in recall),
        tone_n=len(polarity),tone_covered=len(known),tone_match=sum(a==b for a,b in known),tone_conflict=sum(a!=b for a,b in known),
        insensitive=sum(x[2]==y[2] for x,y in zip(polarity[::2],polarity[1::2])))
    return result
if __name__=='__main__':
    rows,df,n=prepare()
    items=sessions()
    source=human(rows,df,n)
    (root/'reference.json').write_text(json.dumps(source,indent=2)+'\n')
    for tag in sys.argv[1:]:
        result=grade(tag,items,df,n)
        (root/(tag+'-quality.json')).write_text(json.dumps(result,indent=2)+'\n')
        print(tag,result['contrast'],flush=True)
