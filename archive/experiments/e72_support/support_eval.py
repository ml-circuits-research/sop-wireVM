"""Actual ToolChat responses on fresh, counterfactual, and previously visible panels."""
from collections import Counter,defaultdict
import copy,io,json,hashlib
from scenarios import ROOT, WORK, OWNERS, VALUES, FILLER, readings, data
from wirevm import parse
from wirevm.tools import chat,dialogue,session,source_match,toolvss
from wirevm.toolvss import ToolChat
from experiments.e66_reactions.assemble_reactions import build
from experiments.e37_planning.export import publish
from intervals import compare
from encode import panel, ROOT as E70
from bootstrap import published

ARMS = ('base','learned')
COLUMNS = ['reply','act','evidence','answered','cited','uncertain','fact','request','lookup','calls']
HEADER = [a+'_'+k for a in ARMS for k in COLUMNS]


def models():
    report = json.loads((ROOT/'fit.json').read_text())['archive']
    old = build('e63')
    new = (WORK/'toolVSS-e72.zip').read_bytes()
    assert hashlib.sha256(old).hexdigest()==report['parent_sha256']
    assert hashlib.sha256(new).hexdigest()==report['sha256']
    return [ToolChat(io.BytesIO(b)) for b in (old,new)]


def snapshot(bot):
    result = copy.copy(bot)
    result.history = dict(bot.history)
    result.previous = list(bot.previous)
    result.kb = dict(bot.kb)
    return result


def history(bot,texts,graphs):
    bot.reset()
    for t in texts:
        bot.respond(dict(circuits=[graphs[t]]))
    return snapshot(bot)


def response(prior,graph,owner,field,target=None,value=''):
    bot = snapshot(prior)
    # The policy receives the original reading alone. All gold-based inspection follows execution.
    outcome = bot.respond(dict(circuits=[graph]))
    answer,e = outcome['text'],bot.evidence
    act = bot.explanation.get('act','')
    if answer:
        assert outcome['circuits'] and bot.calls[-1].type=='tool.halt'
    cited = bool(e and len(e)==4)
    if cited:
        assert e[0] in prior.history and e[1] in prior.history[e[0]].all('member')
        assert prior.history[e[0]].get('speaker')=='user'
        assert [call.type for call in bot.calls]==['tool.consult','tool.remind','tool.say','tool.halt']
        assert answer==dialogue.assertion(bot.explanation['lookup']['value'])
    matcher = bot.kb.get('source_matcher')
    fact = False
    src = f'u{2*target}' if target is not None else None
    if graph:
        vm = toolvss.begin(prior.kb,graph,prior.index,prior.history,previous=prior.previous,machine=chat.ChatVM)
        turn = next(iter(vm.wmem.values()))
        ask = (matcher.query if matcher else session.request)(parse(graph),turn)
        lookup = session.lookup(vm,turn)
        if src:
            header = prior.history[src]
            claim = (source_match.projected_claim if matcher else session.claim)(
                [prior.history[k] for k in header.all('member')],header)
            fact = bool(claim and claim['positive'] and (claim['owner'],claim['field'],claim['value'])==(owner,field,value))
    else:
        ask = lookup = None
    found = bool(src and lookup and lookup['status']=='found' and
                 (lookup['owner'],lookup['field'],lookup['turn'],lookup['value'])==(owner,field,src,value))
    exact = bool(src and cited and e[0]==src and e[2:]==(owner,field) and answer==value+'.')
    if exact:
        assert found and fact
    return [answer,act,'|'.join(e or ()),int(exact),int(cited),int(act in ('scope','clarify')),
            int(fact),int(bool(ask and ask[0]==owner)),int(found),' '.join(w.type for w in bot.calls)]


def save(name,header,records,report):
    domain = 'toolVSS/support-'+name+'-v1'
    report.update(domain=domain,rows=len(records),sha=publish(domain,header,records))
    (ROOT/(name+'.json')).write_text(json.dumps(report,indent=2)+'\n')


def assess(records):
    outcomes = defaultdict(list)
    counts = {a:Counter() for a in ARMS}
    for r in records:
        measures = defaultdict(list)
        for a in ARMS:
            pos,neg = a+'_full_',a+'_absent_'
            ok = bool(int(r[pos+'answered']))
            text = r[neg+'reply']
            wrong = bool(int(r[neg+'cited'])) or text.rstrip('.!?') in VALUES['test']
            absent = bool(text.strip()) and not wrong
            explicit = absent and bool(int(r[neg+'uncertain']))
            values = dict(pair=ok and absent,answered=ok,wrong_absent=wrong,explicit_absent=explicit,
                          explicit_pair=ok and explicit,wrong_full=bool(int(r[pos+'cited'])) and not ok,
                          fact=int(r[pos+'fact']),request=int(r[pos+'request']),found=int(r[pos+'lookup']),
                          blanks=int(not text.strip())+int(not r[pos+'reply'].strip()))
            counts[a].update(values)
            for name,v in values.items():
                if name!='blanks':
                    measures[name].append(v)
        for key,vs in measures.items():
            outcomes[key].append([r['field'],*vs])
        for k in ('renamed','inverted','owner','pattern'):
            outcomes['pair_'+k+r[k]].append([r['field'],*measures['pair']])
    return dict(counts=counts,metrics={k:compare(v,72001) for k,v in outcomes.items()})


def primary(bots,graphs,sink=save):
    header = ['id','field','owner','inverted','pattern','renamed','swap','target','value','question']
    results = []
    old_key = None
    for r in data('test'):
        owner = OWNERS[int(r['owner'])]
        target = int(r['target'])
        statements = [r['s'+str(i)] for i in range(4)]
        # Four fixed fillers follow the facts so neither latest turn nor a cached answer can identify the source.
        row = [r[k] for k in header]
        key = (r['field'],r['owner'],r['inverted'])
        if key!=old_key:
            cache = {}
            old_key = key
        for j,bot in enumerate(bots):
            for drop in [False,True]:
                texts = tuple(s for i,s in enumerate(statements) if not drop or i!=target)+tuple(FILLER)
                if (j,texts) not in cache:
                    cache[j,texts] = history(bot,texts,graphs)
                row += response(cache[j,texts],graphs[r['question']],owner,r['field'],
                                None if drop else target,r['value'])
        results.append(row)
    header += [a+'_'+mode+'_'+c for a in ARMS for mode in ('full','absent') for c in COLUMNS]
    assert len(results)==1280
    summary = assess(dict(zip(header,r,strict=True)) for r in results)
    sink('primary',header,results,summary)
    print(summary['counts'],flush=True)


def controls(bots,graphs,sink=save):
    results = []
    counts = defaultdict(Counter)
    for r in data('controls'):
        texts = [r[k] for k in ('first','second') if r[k]]
        row = [r[k] for k in ('field','owner','kind','expected')]
        for a,bot in zip(ARMS,bots):
            actual = response(history(bot,texts,graphs),graphs[r['question']],OWNERS[int(r['owner'])],
                              r['field'],len(texts)-1 if r['expected'] else None,r['expected'])
            row += actual
            passed = actual[3] if r['expected'] else int(bool(actual[0]) and not actual[4] and
                                                           actual[0].rstrip('.!?') not in VALUES['test'])
            counts[r['kind']].update({a:passed})
        counts[r['kind']]['n'] += 1
        results.append(row)
    sink('control-replies',['field','owner','kind','expected',*HEADER],results,dict(counts=counts))
    print(counts,flush=True)


def diagnostic(bots):
    spec = json.loads((E70/'memory-control.json').read_text())
    old = {(r['id'],r['owner'],r['condition']):r for r in published(
        'toolVSS/semantic-source-controls-v1',spec['manifest_sha256'])}
    frozen = panel()
    texts = sorted({r[k] for r in frozen for k in ('s0','s1','s2','s3','user_question','assistant_question')})
    graphs = dict(zip(texts,bots[0].reader.read(texts),strict=True))
    totals = {a:Counter() for a in ARMS}
    trace = []
    for r in frozen:
        statements = [r[f's{i}'] for i in range(4)]
        paired = {a:True for a in ARMS}
        full = [history(b,statements,graphs) for b in bots]
        for owner in OWNERS:
            q = graphs[r[owner+'_question']]
            target = int(r[owner+'_turn'])
            for mode in ['full','absent']:
                previous = old[r['id'],owner,mode]
                if mode=='absent' and previous['query_and_claims']!='1':
                    continue
                trace_row = [r['id'],owner,mode]
                for j,(a,bot) in enumerate(zip(ARMS,bots)):
                    prior = full[j] if mode=='full' else history(bot,statements[:target]+statements[target+1:],graphs)
                    actual = response(prior,q,owner,r['field'],target if mode=='full' else None,r[owner+'_value'])
                    if not j:
                        assert actual[0]==previous['original_text'] and actual[2]==previous['original_evidence']
                    if mode=='full':
                        paired[a] &= bool(actual[3])
                        totals[a].update(correct=actual[3],wrong=actual[4]-actual[3])
                    else:
                        totals[a].update(absent=1,wrong_absent=actual[4])
                    trace_row.extend(actual)
                trace.append(trace_row)
        for a in ARMS:
            totals[a].update(sessions=int(paired[a]))
            totals[a]['inv'+r['inverted']+'_alias'+r['synonym']] += int(paired[a])
    assert len(trace)==1920
    save('earlier',['id','owner','mode',*HEADER],trace,dict(counts=totals))
    print(totals,flush=True)


if __name__=='__main__':
    import sys
    bots = models()
    graphs = readings()
    for bot in bots:
        bot.reader.known.update(graphs)
    for task in sys.argv[1:]:
        if task=='earlier':
            diagnostic(bots)
        else:
            {'primary':primary,'controls':controls}[task](bots,graphs)
