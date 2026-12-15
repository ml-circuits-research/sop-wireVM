"""Frozen action checks and blind paired conversations. No labels reach either model."""
from collections import Counter
import csv,json,random,re,hashlib,sys
from pathlib import Path
from wirevm.converse import open_chat,read_turns
from wirevm import textdata
from examples import ROOT,WORK,BANK

PERSONA={r['field']:r['utterance'] for r in csv.DictReader(open('worlds/dialogue/persona.csv'))}
ALLOWED={'positive':{'positive','celebrate','relief','enjoy','fun'},
         'negative':{'difficult','support'},
         'greet':{'greet','greeting'},'bye':{'bye','leave'}}
TEXTS={r['text']:r['group'] for r in csv.DictReader(BANK.open())}
BANNED_ADVICE=re.compile(r"\b(should|must|try|ought|need to|my advice|suggest|how about|why don.t you)\b",re.I)


def panel():
    for line in (ROOT/'frozen.sha256').read_text().splitlines():
        digest,path=line.split()
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
    scripts=(ROOT/'scripts.txt').read_text().strip().split('\n\n')
    assert len(scripts)==20
    for i,part in enumerate(scripts,1):
        turns=part.splitlines()
        assert len(turns)==8
        for j,t in enumerate(turns,1):
            target,_,prompt=t.rpartition('|')
            yield i,j,prompt,target


def grade(tag,answer,bot):
    if not tag:
        return '',None
    if not answer:
        return (tag if tag in ALLOWED or tag.startswith('no') else 'persona' if tag in PERSONA else 'value'),False
    if tag in PERSONA:
        return 'persona',answer==PERSONA[tag]
    if tag in ALLOWED:
        opening=textdata.sentences(answer)[0]
        return tag,TEXTS.get(answer,TEXTS.get(opening)) in ALLOWED[tag]
    if tag=='noquestion':
        return tag,'?' not in answer
    if tag=='noadvice':
        return tag,not bool(BANNED_ADVICE.search(answer))
    proof=bot.explanation.get('reasoning',{})
    supported=proof.get('status')=='supported' and proof.get('proofs') and any(w.type=='tool.answer' for w in bot.calls)
    return 'value',answer==tag+'.' and bool(bot.evidence or supported)


def evaluate(model,tag,output=ROOT):
    bot=open_chat(model,strategy='toolVSS')
    inputs=list(panel())
    texts=[s for _,_,text,_ in inputs for s in textdata.sentences(text)]
    sops=bot.reader.read(texts,jobs=6,chunk=30)
    if bot.policy is None:
        from wirevm.tools.conversation import topic_variants
        from wirevm import parse
        bot.reader.read(sorted({q for s in sops if s for w in parse(s) if w.type=='syntax.nominal'
                                for _,q in topic_variants(w)}),jobs=7,chunk=40)
    rows=[]
    totals=Counter()
    types=Counter()
    expected=Counter()
    hits=Counter()
    for i,j,text,target in inputs:
        if j==1:
            used=set()
            bot.reset()
        inp=read_turns([text],reader=bot.reader)[0]
        reply=bot.respond(inp)
        a=reply['text']
        act=bot.explanation.get('act',bot.calls[0].type if bot.calls else 'none')
        kind,passed=grade(target,a,bot)
        if kind:
            hits[kind]+=int(passed)
            expected[kind]+=1
        totals['turns']+=1
        totals['empty']+=int(not a)
        totals['question']+=int('?' in a)
        totals['repeat']+=int(bool(a) and a in used)
        totals['clarified_input']+=reply['status']=='clarified'
        types[act]+=1
        used.add(a)
        rows.append([i,j,text,a,kind,passed,act,' '.join(w.type[5:] for w in bot.calls),str(bot.evidence or '')])
    report=dict(digest=hashlib.sha256(Path(model).read_bytes()).hexdigest(),totals=totals,
                distinct=len({r[3] for r in rows if r[3]}),hits=hits,expected=expected,actions=types)
    with (output/(tag+'-panel.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['session','turn','user','response','metric','passed','choice','calls','source'])
        w.writerows(rows)
    (output/(tag+'-panel.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(tag,report,flush=True)


def blind(tag='e56',output=ROOT,seed=560013,reference='e48',source=ROOT):
    with (source/(reference+'-panel.csv')).open() as src, (output/(tag+'-panel.csv')).open() as dst:
        a,b=list(csv.DictReader(src)),list(csv.DictReader(dst))
    assert len(a)==len(b)==160
    rng=random.Random(seed)
    keys=['A']*10+['B']*10
    rng.shuffle(keys)
    intro=['# 20 conversations · blind review','',
           'Choose A, B or a tie for each conversation. Judge whether the assistant follows the speaker, responds naturally and respects requests. Mark the first awkward turn. An empty answer is shown as ∅.','']
    for i,key in enumerate(keys,1):
        intro.extend([f'## {i:02}','','| Turn | User | A | B |','|---:|---|---|---|'])
        for j in range(8):
            n=(i-1)*8+j
            assert a[n]['user']==b[n]['user']
            x,y=[r[n]['response'] or '∅' for r in ((a,b) if key=='A' else (b,a))]
            intro.append(f"| {j+1} | {a[n]['user']} | {x} | {y} |")
        intro.extend(['','Preference ____   First awkward turn ____   Reason ____',''])
    (output/'review-20.md').write_text('\n'.join(intro).rstrip()+'\n')
    with (output/'review-key.csv').open('w') as f:
        csv.writer(f,lineterminator='\n').writerows([['session',reference+'_column'],*enumerate(keys,1)])


if __name__=='__main__':
    if sys.argv[1]=='blind':
        blind()
    else:
        evaluate(*sys.argv[1:])
