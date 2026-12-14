"""Select already formalized, short conversational turns suitable for assistant practice."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import Counter
import csv,json,re,os,random,sys,hashlib
from wirevm import corpus
from wirevm.sop import parse
root=Path(__file__).parent
base=Path(os.getenv('WIREVM_DATA','../external-data/wirevm'))/'e16'
def norm(s):return ' '.join(re.findall(r"[a-z0-9]+",s.casefold()))
def panels():
    forbidden=set()
    for file in ['e13_dialogue/cases','e13_dialogue/contrast','e14_pairs/cases','e16_transfer/cases']:
        with (root.parent/(file+'.csv')).open() as f:
            forbidden.update(norm(v) for r in csv.DictReader(f) for k,v in r.items() if k in ('lead','left','right','user'))
    for r in json.loads((root.parent/'e14_pairs/nuance-rvss.json').read_text()):
        forbidden.add(norm(r['user']))
    return forbidden

reaction=re.compile(r"^(?:(?:oh|ah|wow|hey|well|hmm|yeah|so|okay|ok|hi|hello|really|sure|absolutely|of course|congratulations|nice|great|awesome|sorry|thanks|thank you|good luck|no problem|that(?:'s| is| sounds| must| seems| makes| can)|it sounds|sounds|i(?:'m| am) (?:sorry|glad|happy|here)|i (?:can imagine|understand|see|hope)|tell me|what|how|why|are you|do you|did you|have you|would you|can you|is there|is that|you (?:must|sound|seem|can)|don't worry|take care)\b)",re.I)
personal=re.compile(r"\b(?:my|mine|our|ours|we|us|i(?:'ll|'d|'ve)?(?! (?:hope|understand|see|am (?:sorry|happy|glad|here)|can imagine)\b|'m (?:sorry|happy|glad|here)\b))\b|\[|\]|\d",re.I)
def eligible(u,a,held):
    q,t=u['text'],a['text']
    if not 4<=len(q.split())<=27 or not 3<=len(t.split())<=17 or len(a['circuits'])>2:return False
    if not reaction.search(t) or personal.search(t) or norm(q) in held:return False
    if re.search(r'\b(?:fuck|shit|bitch|sex|kill|gun|murder|suicide|rape|dead|die|hospital|pregnant|doctor|drug|surgery|police|jail|bloody|divorce|hate)\w*\b|[\[\]]',q+' '+t,re.I):return False
    if re.search(r"\b(?:babe|honey|dear|sweetheart|darling|baby|sweetie|mom|dad|sir|ma'am|buddy|son|bro|dude|sis|man|me too|same here|me neither|miss you|love you|let me|tell your|send me|meet you at|pick you up|come over|let's go|see you there|your father|your mother|previously)\b",t,re.I):return False
    if re.search(r'\b(?:you (?:should|need to|have to)|must be a|go to the|you better|just do|you idiot)\b',t,re.I):return False
    if re.search(r"\b[A-Z][a-z]+\b",re.sub(r"(^|[.!?] +)[A-Z]","",t)):return False
    if norm(q)==norm(t):return False
    return True

def select(i):
    domain=f'scale-soda-{i:04d}'
    held=panels()
    items=[]
    stats=Counter()
    for uid,split,ts in corpus.load(domain):
        if split!='train' or not all(all(t['circuits']) for t in ts):continue
        if len({t['role'] for t in ts})!=2:continue
        for j in range(1,len(ts)):
            u,a=ts[j-1:j+1]
            if u['role']==a['role']:continue
            stats['adjacent']+=1
            if not eligible(u,a,held):continue
            items.append((uid,j,u,a))
    path=base/(domain+'.jsonl')
    with path.open('w') as f:
        for x in items:f.write(json.dumps(x)+'\n')
    return domain,stats['adjacent'],len(items)
def candidates():
    for i in range(32):
        domain=f'scale-soda-{i:04d}'
        with (base/(domain+'.jsonl')).open() as f:
            for line in f:
                uid,j,u,a=json.loads(line)
                yield domain,uid,j,u,a
def selection(vocab):
    seen=set()
    frequency=Counter()
    for domain,uid,j,u,a in candidates():
        q,r=norm(u['text']),norm(a['text'])
        if q in seen or frequency[r]>=12:continue
        values=lambda t:{v for c in t['circuits'] for w in parse(c) for _,v in w.strings()}
        missing=values(a)-vocab
        if missing and missing-values(u):continue
        seen.add(q)
        frequency[r]+=1
        yield domain,uid,j,dict(u,role='user'),dict(a,role='assistant')
if __name__=='__main__':
    base.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(8) as p:
        stats=list(p.map(select,range(32)))
    print(sum(x[1] for x in stats),sum(x[2] for x in stats),flush=True)
    vocab=set(json.loads((base.parent/'models/vsa-scale/vocab.json').read_text()))
    answers=Counter()
    digest=hashlib.sha256()
    with (base/'selected.jsonl').open('w') as f:
        for item in selection(vocab):
            t=json.dumps(item,ensure_ascii=False)
            f.write(t+'\n')
            digest.update((t+'\n').encode())
            answers[norm(item[-1]['text'])]+=1
    out=dict(shards=stats,items=sum(answers.values()),unique_replies=len(answers),sha256=digest.hexdigest())
    (root/'selection.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out['items'],len(answers),flush=True)
