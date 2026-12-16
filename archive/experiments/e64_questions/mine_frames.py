"""Estimate distributions of bound question forms by participant, predicate and attachment."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv,gzip,re,json
from survey import ROOT,WORK
from explore import TERM
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.tools import event_key
from wirevm.tools.followup import ROLES,argument,linked_question


def scan(i):
    counts=Counter()
    rows=[]
    with gzip.open(WORK/f'reuse-scale-soda-{i:04}.csv.gz','rt') as f:
        for uid,turn,idx,t,g,q,h,pat,x,v in csv.reader(f):
            if not v or ' ' in v or pat.count('{v}')!=1 or pat.count('{x}')>1:
                continue
            tokens=TERM.findall(pat.replace('{v}','').replace('{x}','').lower())
            if not tokens or tokens[0] not in ROLES['open'] or set(tokens[1:])-(ROLES['grammar']|ROLES['dimension']):
                continue
            counts['open_words']+=1
            a=argument(parse(multiline(g)))
            if not a or event_key.lemma(a['verb'])!=event_key.lemma(v):
                continue
            counts['matched_predicate']+=1
            if '{x}' in pat:
                if not a['noun'] or a['noun'].casefold()!=x:
                    continue
            elif a['noun'] and not set(tokens)&ROLES['dimension']:
                continue
            pronouns=set(tokens)&ROLES['pronoun']
            if pronouns and a['role']!='pronoun:'+next(iter(sorted(pronouns))):
                continue
            if not linked_question(parse(multiline(h)),v,x if '{x}' in pat else ''):
                continue
            if pat.format(v=v,x=x)!=q:
                continue
            rows.append([i,uid,turn,idx,a['key'],a['noun'],a['article'],pat,v])
    return counts,rows


def run():
    event_key.wordnet()
    rows=[]
    totals=Counter()
    with ProcessPoolExecutor(10) as p:
        for counts,part in p.map(scan,range(120)):
            totals.update(counts)
            rows.extend(part)
    with (WORK/'links.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['module','conversation','turn','sentence','predicate','noun','article','form','question_verb'])
        w.writerows(rows)
    totals['verified_attachment']=len(rows)
    print(totals)
    (ROOT/'mine.json').write_text(json.dumps(totals,indent=2)+'\n')
    summary=defaultdict(list)
    for r in rows:
        summary[r[4],r[7],r[8]].append(r[5])
    for key,values in sorted(summary.items(),key=lambda kv:-len(kv[1])):
        if len(values)>=5:
            print(len(values),len(set(values)),*key,','.join(sorted(set(values))[:5]))


if __name__=='__main__':
    run()
