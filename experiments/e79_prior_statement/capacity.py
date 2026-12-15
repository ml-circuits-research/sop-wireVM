"""Audit the outer policy's executable content paths, independently of their learned score.

No lexical similarity threshold or response key enters the measurements. Fixed words
may still be adequate replies. An opportunity is counted even if realization would fail.
"""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv,json,io,itertools,sys
from contexts import BASE,WORK,digest,ToolChat,restore,publish,corpus,published
from collect_answers import previous,panel,multiline
from experiments.e66_reactions.assemble_reactions import build
from wirevm import VM,serialize,Refused
from wirevm.tools import toolvss,chat,conversation
from wirevm.converse import read_turns
from wirevm.reading import Readings
from wirevm.textdata import sentences

HERE=BASE.parent/'e66_reactions'
ARMS=['review','research']


def cohort():
    by_module=defaultdict(dict)
    with (HERE/'long-sources.csv').open() as f:
        for r in csv.DictReader(f):
            by_module[int(r['module'])][r['uid']]=r
    for i,g in by_module.items():
        for u,_,ts in corpus.load(f'scale-soda-{i:04}'):
            if u in g:
                subset=[t for t in ts if t['role']==ts[0]['role']][:10]
                assert digest(json.dumps(subset,sort_keys=True).encode())==g[u]['sha256_first_ten']
                yield u,[t['text'] for t in subset]


def sources():
    path=BASE/'long-inputs.json'
    if not path.exists():
        reader=Readings('rvss')
        allrows=[]
        for u,ts in cohort():
            for j,(m,gs) in enumerate(zip(ts,read_turns(ts,reader=reader),strict=True)):
                allrows.extend([u,j,m,idx,(g or '').replace('\n',' ')] for idx,g in enumerate(gs['circuits']))
        name='toolVSS/response-history-long-inputs-v1'
        sha=publish(name,'uid turn text sentence syntax'.split(),allrows)
        path.write_text(json.dumps(dict(domain=name,sha=sha,reader=reader.cache_key),indent=2)+'\n')
    meta=json.loads(path.read_text())
    result=[]
    for u,items in itertools.groupby(published(meta['domain'],meta['sha']),lambda r:r['uid']):
        conversation_rows=[]
        for j,ts in itertools.groupby(items,lambda r:r['turn']):
            rows=list(ts)
            conversation_rows.append((u,int(j),rows[0]['text'],[multiline(t['syntax']) if t['syntax'] else None for t in rows]))
        assert len(conversation_rows)==10
        result.append(('long',conversation_rows))
    assert len(result)==20
    for r,(u,gs) in zip(panel(),itertools.groupby(previous('readings'),key=lambda r:r['uid']),strict=True):
        assert r['uid']==u
        result.append(('isolated',[(u,0,r['text'],[multiline(t['syntax']) if t['syntax'] else None for t in gs])]))
    assert len(result)==5020
    return result


def init(raw):
    global bot,phrases
    bot=ToolChat(io.BytesIO(raw))
    phrases=set(t for ts in bot.kb['bank'].values() for t in ts)
    for name in bot.policy['names']:
        if name.startswith('join:'):
            _,a,b=name.split(':')
            phrases.update(x+' '+y for x in bot.kb['bank'][a] for y in bot.kb['bank'][b])
    phrases.update(conversation.SURFACES.values())
    phrases.update(t for ts in bot.kb['phrases'].values() for t in ts)


def audit(state):
    tag,sequence=state
    bot.reset()
    out=[]
    for u,j,text,gs in sequence:
        assert not bot.entries
        found=binding=verdict=False
        status='unread'
        memory='unread'
        if gs and all(gs):
            wires={}
            for i,sop in enumerate(gs):
                VM(ctxt=wires,name=f's{i}').remember(sop)
            vm=toolvss.begin(bot.kb,serialize(wires.values()),bot.index,bot.history,
                             bot.entries,bot.previous,machine=bot.machine)
            # Force each dynamic path on a fresh fork before any speech.
            branch=vm.fork()
            try:
                key,=chat.take(branch,'consult',next(iter(vm.wmem)))
                found=branch.wmem[key].type=='dialog.reference'
                memory=branch.proof['lookup']['status']
            except Refused:
                memory='unavailable'
            branch=vm.fork()
            try:
                key,=chat.take(branch,'infer',next(iter(vm.wmem)))
                status=branch.wmem[key].get('status')
                binding=bool(branch.wmem[key].get('answer'))
                verdict=status in ('supported','refuted') and bool(branch.proof['reasoning'].get('proofs'))
            except Refused:
                status='unavailable'
        result=bot.respond(dict(circuits=gs))
        act=bot.explanation.get('act','')
        emitted=result['text']
        assert emitted and (emitted in phrases or found or binding),(u,j,emitted)
        out.append([tag,u,j,memory,status,int(found),int(binding),int(verdict),act,emitted,int(emitted in phrases)])
    return out


def main():
    source=sources()
    report={}
    for arm in ARMS:
        raw=build('e63') if arm=='review' else restore()
        init(raw)
        menu=set(str(k) for k in bot.policy['names'])
        assert {n for n in menu if n.startswith('@')}=={'@consult','@infer','@inspect'}
        assert not menu.intersection({'reflect','event-bound','event-evidence'})
        assert not set(bot.policy).intersection({'binding_weights'})
        assert not set(bot.kb).intersection({'event_questions','followups'})
        assert menu.issubset(set(bot.kb['bank'])|{n for n in menu if n.startswith(('join:','@'))})
        positives=[]
        for msgs in [['My name is Ada.','What is my name?'],
                     ['Mia owns Rex.','Rex is a poodle.','Who owns a mammal?']]:
            tests=read_turns(msgs,reader=bot.reader)
            case=audit(('control',[('check',i,t,u['circuits']) for i,(t,u) in enumerate(zip(msgs,tests))]))
            positives.append(case[-1])
        assert positives[0][5] and positives[1][6] and positives[1][7]
        counts=dict(controls=positives,sha=digest(raw),actions=sorted(menu),families=len(bot.kb['bank']),
                    bank=len(set(t for ts in bot.kb['bank'].values() for t in ts)))
        with ProcessPoolExecutor(7) as pool:
            rows=[r for group in pool.map(audit,source,chunksize=25) for r in group]
        for tag in ['isolated','long']:
            selected=[r for r in rows if r[0]==tag]
            counts[tag]=dict(n=len(selected),memory=Counter(r[3] for r in selected),inference=Counter(r[4] for r in selected),
                             opportunity=sum(int(any(r[5:8])) for r in selected),
                             variable=sum(int(any(r[5:7])) for r in selected),
                             fixed=sum(r[-1] for r in selected),distinct=len({r[-2] for r in selected}),
                             actions=Counter(r[8] for r in selected))
            print(arm,tag,{k:v for k,v in counts[tag].items() if k!='actions'},flush=True)
        name='toolVSS/response-history-'+arm+'-capacity-v1'
        counts['ledger']=dict(domain=name,sha=publish(name,'panel uid turn memory reasoning recalled binding proof action text fixed'.split(),rows))
        report[arm]=counts
    (BASE/'capacity.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
