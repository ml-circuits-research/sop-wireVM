"""Count variation separately from board bindings and the number of successful executions."""
import re,sys,collections,statistics
from functools import lru_cache
from gateway import HOME,read
from groups import groups,DYNAMIC,group,parse
from training import alternatives,INDEX,fingerprint,sha256,episodes,json

FILLER=re.compile(r'^(?:(?:can|could|would|will) you |(?:please|kindly) |(?:i would|i d) like (?:you to )?|would you mind |if you (?:could|can) )+')
ENDING=re.compile(r'(?: (?:please|kindly|thanks|thank you|for me|if you can))+$')
def core(s):
    s=DYNAMIC.sub(' SLOT ',s)
    s=' '.join(re.findall(r'\w+',s.casefold()))
    s=ENDING.sub('',FILLER.sub('',s))
    return tuple('slot' if w.isdecimal() else w for w in s.split())

def near(a,b):
    """At most one token insertion, deletion or exchange of one token for another."""
    if len(a)>len(b):a,b=b,a
    if len(b)>len(a)+1:return False
    for p,(x,y) in enumerate(zip(a,b)):
        if x!=y:return a[p+(len(a)==len(b)):]==b[p+1:]
    return True

def spread(original,texts):
    base=core(original)
    unique=set(map(core,texts))-{base,()}
    # Deterministic lower bound on how many mutually separated alternatives can be selected.
    chosen=[base]
    for x in sorted(unique,key=lambda a:(len(a),a)):
        if all(not near(x,y) for y in chosen):chosen.append(x)
    return len(unique),len(chosen)-1

def summary(values):
    ordered=sorted(values)
    n=len(ordered)
    if not n:return dict(n=0)
    return dict(n=n,p10=ordered[n//10],median=statistics.median(ordered),
                p90=ordered[n*9//10],mean=round(sum(ordered)/n,2),
                at_least_ten=sum(v>=10 for v in ordered))

def screen():
    inventory={r['id']:r for r in groups()}
    passed=collections.defaultdict(set)
    for f in (HOME/'checked').glob('*.gz'):
        v=read(f)
        assert v['valid'] and v['control']
        rows=read(HOME/'candidates'/f.name)['rows']
        for r in rows:
            for j,t in enumerate(r['text'],1):
                if j not in v['verdicts'][r['id']]:passed[r['id']].add(t)
    report={}
    for kind in ['editor','chat']:
        stats=[]
        for uid,texts in passed.items():
            r=inventory[uid]
            if r['kind']!=kind:continue
            if len(texts)>=10:stats.append((len(texts),*spread(r['text'],texts)))
        report[kind]=dict(zip(['screened','cores','separated'],map(summary,zip(*stats))))
    (HOME/'screen-spread.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)

def structure(s):
    # Keep wire types, field names, clause form and references, remove lexical payloads.
    return re.sub(r'"(?:\\.|[^"\\])*"', '"_"',s)

@lru_cache(2048)
def matcher(values):
    return re.compile(r'(?<!\w)(?:'+'|'.join(map(re.escape,values))+r')(?!\w)')

def redact(text,bindings):
    if not bindings:return text
    reverse={v:k for k,v in bindings.items()}
    return matcher(tuple(sorted(reverse,key=lambda v:(-len(v),v)))).sub(lambda m:reverse[m[0]],text)

def release():
    turns=collections.defaultdict(list)
    for r in alternatives():
        turns[r['source'],r['session'],int(r['turn'])].append((r['text'],hash(structure(r['syntax']))))
    stats=collections.defaultdict(list)
    seen=set()
    groups_seen=set()
    totals=collections.defaultdict(collections.Counter)
    by_tool=collections.defaultdict(collections.Counter)
    all_sources=collections.defaultdict(set)
    structures=collections.defaultdict(set)
    covered=collections.defaultdict(set)
    for ep in episodes(('train',)):
        for r in ep:
            records=turns.pop((r['source'],r['session'],int(r['turn'])),None)
            uid,family,orig,params=group(r)
            all_sources[family].add(uid)
            tools={w.type for w in parse(r['calls'])}
            for stats_row in [totals[family],*(by_tool[t] for t in tools)]:
                stats_row['base_turns']+=1
                if records:
                    stats_row['with_alternatives']+=1
                    stats_row['alternatives']+=len(records)
                    stats_row['at_least_ten']+=int(len(records)>=10)
            if not records:continue
            covered[family].add(uid)
            structures[family].update(s for _,s in records)
            masked=[redact(s,params) for s,_ in records]
            seen.update(core(s) for s in masked)
            groups_seen.add(uid)
            if len(records)<10:continue
            diff=len({s for _,s in records}-{hash(structure(r['syntax']))})
            stats[family].append((len(records),*spread(orig,masked),diff))
    assert not turns
    assert len(seen)==sum(1 for _ in alternatives()), 'Repeated construction in distinct training list'
    report=dict(base=fingerprint(),index=sha256(INDEX.read_bytes()).hexdigest(),
                distinct_source_templates_covered=len(groups_seen),
                distinct_alternative_cores_across_turns=len(seen),turns_with_ten_or_more={})
    report['by_family']={f:dict(totals[f],base_wordings=len(all_sources[f]),
                                 covered_wordings=len(covered[f]),syntax_patterns=len(structures[f]))
                         for f in totals}
    report['by_tool_including_multi_call_turns']=dict(by_tool)
    for f in stats:
        report['turns_with_ten_or_more'][f]=dict(zip(
            ['executed','cores','separated','new_syntax_structures'],map(summary,zip(*stats[f]))))
    (INDEX.parent/'diversity.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(report['by_family'],report['turns_with_ten_or_more'])

if __name__=='__main__':
    assert near(('one','two'),('one','three'))
    assert near(('move','box'),('move','the','box'))
    assert not near(('A','to','B'),('B','to','A'))
    assert spread('Move X1.', ['Could you please move X1 for me?', 'Shift X1!', 'I want X1 moved.'])==(2,1)
    if sys.argv[1]=='screen':screen()
    else:release()
