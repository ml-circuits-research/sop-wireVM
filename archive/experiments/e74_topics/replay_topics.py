"""Evaluate the delivered text of each fixed arm. Keep empty and unchanged answers."""
from collections import defaultdict,Counter
import itertools,hashlib,csv,json,sys
from assemble_topics import agents
from event_data import HERE,STORE,multiline,key
from bootstrap import published
from intervals import compare
from wirevm import parse,VM,serialize
from wirevm.tools import grounded_reaction as tool
from experiments.e37_planning.export import publish


def cases():
    s = json.loads((HERE/'read.json').read_text())
    isolated = [(r['uid'],int(r['turn'])) for r in published(s['index'],s['index_sha'])]
    with (HERE/'panel.csv').open() as f:
        panel = [(r['uid'],i) for r in csv.DictReader(f) for i in range(10)]
    for i,(ident,g) in enumerate(itertools.groupby(published(s['domain'],s['sha']),lambda r:int(r['id']))):
        rows = list(g)
        assert i==ident
        data = [multiline(r['syntax']) if r['syntax'] else None for r in rows]
        uid,index = (isolated+panel)[i]
        yield ('single' if i<len(isolated) else 'panel'),uid,index,rows[0]['text'],data


def observed(bot,graphs):
    out = bot.respond(dict(circuits=graphs))
    text = out['text']
    report = bot.explanation.get('binding_check',{})
    bound = report.get('status')=='verified'
    if bound:
        assert bot.evidence==(report['turn'],report['clause'],'reflection')
        assert report['clause'] in bot.history[report['turn']].all('member')
        assert bot.history[report['turn']].get('speaker')=='user'
        wires = parse(graphs[report['sentence']])
        assert bot.evidence[1].endswith('.'+tool.anchor(wires).id)
        assert [w.type for w in bot.calls]==['tool.listen','tool.reflect','tool.say','tool.halt']
        assert len(out['circuits'])==1 and text==report['text']
        assert tool.verified(wires,tool.anchor(wires),out['circuits'][0])
        recited = {}
        VM(ctxt=recited,name='answer').remember(bot.reader.read([text])[0])
        assert serialize(recited.values())==out['circuits'][0]
    return [text,bot.explanation.get('act',''),report.get('status',''),report.get('family',''),
            report.get('sentence',''),report.get('clause',''),report.get('score',''),
            report.get('prefix',''),' '.join(w.type for w in bot.calls)]


ARMS = ('parent','candidate')
FIELDS = 'reply act status family sentence clause score prefix calls'.split()
HEADER = 'split uid turn user'.split()+[a+'_'+k for a in ARMS for k in FIELDS]


def replay():
    local,new = agents()
    result = []
    for split,uid,i,text,graphs in cases():
        row = [split,uid,i,text]
        for bot in [local,new]:
            if split=='single' or not i:
                bot.reset()
            row.extend(observed(bot,graphs))
        result.append(row)
    assert len(result)==2200
    domain = 'toolVSS/reaction-replay-v1'
    spec = dict(domain=domain,sha=publish(domain,HEADER,result))
    (HERE/'replay.json').write_text(json.dumps(spec,indent=2)+'\n')


def analyze():
    spec = json.loads((HERE/'replay.json').read_text())
    rows = list(published(spec['domain'],spec['sha']))
    counts = defaultdict(Counter)
    past = defaultdict(set)
    pairs = defaultdict(list)
    panel = defaultdict(list)
    changed = []
    for r,case in zip(rows,cases(),strict=True):
        split,uid,i,text,graphs = case
        assert r['uid']==uid and r['user']==text and r['split']==split
        c = counts[split]
        c.update(n=1,unread=int(not all(graphs)))
        if r['parent_reply']!=r['candidate_reply']:
            changed.append([r[k] for k in HEADER])
            c['changed']+=1
        if split=='panel':
            panel[uid].append(r)
        c['stage_'+(r['candidate_status'] or 'not_considered')]+=1
        pair = [uid]
        for a in ARMS:
            reply = r[a+'_reply']
            is_bound = r[a+'_status']=='verified'
            pair.append(is_bound)
            c.update({a+'_blank':int(not reply),a+'_questions':int('?' in reply),
                      a+'_literal_copy':int(reply.casefold()==text.casefold()),
                      a+'_reflection':int('tool.reflect' in r[a+'_calls']),a+'_bound':int(is_bound)})
            if is_bound:
                c[a+'_echo_of_entire_single_sentence']+=int(len(graphs)==1)
                c[a+'_family_'+r[a+'_family']]+=1
            if split=='panel':
                c[a+'_repeat']+=int(reply in past[a,uid])
                past[a,uid].add(reply)
        pairs[split].append(pair)
    out = dict(counts=counts,paired={k:compare(v,74001) for k,v in pairs.items()})
    print(counts,flush=True)
    (HERE/'delivered.json').write_text(json.dumps(out,indent=2)+'\n')
    with (HERE/'changes.csv').open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(HEADER)
        w.writerows(changed)
    ids = sorted(panel,key=lambda uid:key('blind|'+uid))
    with (HERE/'review-key.csv').open('w') as f,(HERE/'review-20.md').open('w') as g:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['number','uid','left','right','different'])
        print('# Twenty SODA replays\n\nSame user turns in each column. The two systems see their own replies. Equal answers are included. Choose left, right or tie for the conversation.\n',file=g)
        for j,(uid,turns) in enumerate(panel.items(),1):
            a,b = ARMS if ids.index(uid)<10 else ARMS[::-1]
            w.writerow([j,uid,a,b,int(any(t[a+'_reply']!=t[b+'_reply'] for t in turns))])
            print('## Dialogue',str(j)+'\n\n| User | Left | Right |\n|---|---|---|',file=g)
            for r in turns:
                print('| '+' | '.join(r[k].replace('|','&#124;') for k in ['user',a+'_reply',b+'_reply'])+' |',file=g)
            if j!=len(panel):
                print(file=g)


if __name__=='__main__':
    if '--run' in sys.argv:
        replay()
    analyze()
