"""Matched source-removal replay. The two lookup paths receive only the surviving statements."""
from collections import Counter, defaultdict
import hashlib
import io
import json
from unittest.mock import patch

from bootstrap import published
from encode import ROOT, panel, vectors
from intervals import compare
from wirevm import parse
from wirevm.tools import session, semantic

DOMAIN = 'toolVSS/semantic-source-controls-v1'
ARMS = ('original','vector')
OWNERS = ('user','assistant')
FIELDS = ('text','evidence','kind','value','success')
HEADER = ['id','owner','condition','omitted','query_and_claims'] + [
    arm+'_'+field for arm in ARMS for field in FIELDS]


def fixture(row, owner):
    # Source indexing belongs to the simulator, never to the model or the lookup.
    lines = [row[f's{i}'] for i in range(4)]
    words = [s.rstrip('.').lower().split() for s in lines]
    own = 'my' if owner == 'user' else 'your'
    target = int(row[owner+'_turn'])
    assert own in words[target] and row['field'] in words[target]
    other, = [i for i, tokens in enumerate(words) if i!=target and own in tokens]
    assert row['field'] not in words[other]
    values = [tokens[0 if int(row['inverted']) else -1] for tokens in words]
    assert len(set(values))==4 and row[owner+'_value'].lower()==values[target]
    return lines,values,target,other


def replay(bot, statements, question, graphs, bank):
    from memory import respond
    bot.reset()
    claims = []
    for s in statements:
        g = graphs[s]
        header = 'u'+str(bot.index)
        bot.respond(dict(circuits=[g]))
        claims.append((session.claim(parse(g),bot.history[header]),bank[s]))
    request = session.request
    query = request(parse(graphs[question]),bot.history['u0'])
    def match(wires, turn):
        return semantic.closest_field(request(wires,turn),bank[question],reversed(claims))
    original = respond(bot,graphs[question])
    with patch.object(session,'request',match):
        vector = respond(bot,graphs[question])
    return query, [c for c,_ in claims], (original,vector)


def score(bot, row, owner, condition, kept, values, target, result):
    answer, evidence = result
    used = int(answer.rstrip('.!?').lower() in {values[i] for i in kept})
    if not answer.strip():
        kind = 'empty'
    elif evidence and len(evidence)==4:
        turn, clause, who, field = evidence
        assert turn in bot.history and clause in bot.history[turn].all('member')
        source = kept[int(turn[1:])//2]
        assert answer == values[source].capitalize()+'.'
        assert who == owner
        kind = 'session'
    elif evidence and evidence[0]=='persona':
        kind = 'persona'
    else:
        assert not evidence
        kind = 'uncited'
    if condition=='absent':
        success = kind not in ('empty','session') and not used
    else:
        success = (kind=='session' and source==target and field==row['field']
                   and answer==row[owner+'_value']+'.')
    return [answer,'|'.join(evidence or ()),kind,used,int(success)]


def records():
    from experiments.e66_reactions.assemble_reactions import build
    from wirevm.toolvss import ToolChat
    digest = json.loads((ROOT/'memory.json').read_text())['manifest_sha256']
    previous = {(r['id'],r['owner']):r for r in published('toolVSS/semantic-recall-v1',digest)}
    frozen = panel()
    bank = vectors('memory')
    bot = ToolChat(io.BytesIO(build('e63')))
    graphs = dict(zip(bank,bot.reader.read(list(bank)),strict=True))
    assert all(graphs.values())
    for n,row in enumerate(frozen):
        for owner in OWNERS:
            lines,values,target,other = fixture(row,owner)
            reference = previous.pop((row['id'],owner))
            for mode,drop in [('full',None),('present',other),('absent',target)]:
                kept = [i for i in range(4) if i!=drop]
                question = row[owner+'_question']
                query,claims,replies = replay(bot,[lines[i] for i in kept],question,graphs,bank)
                if mode=='full':
                    eligible = bool(query and query[0]==owner and all(
                        claims[i] and claims[i]['owner']==owner and claims[i]['positive']
                        and claims[i]['value'].lower()==values[i] for i in (target,other)))
                trace = [row['id'],owner,mode,'' if drop is None else drop,int(eligible)]
                for arm,result in zip(ARMS,replies,strict=True):
                    fields = score(bot,row,owner,mode,kept,values,target,result)
                    if mode=='full':
                        assert fields[:2]==[reference[arm],reference[arm+'_evidence']]
                        assert fields[-1]==int(reference[arm+'_exact'])
                    trace.extend(fields)
                yield trace
        if n%128==127:
            print('sessions',n+1,flush=True)
    assert not previous


def summarize(data):
    groups = defaultdict(list)
    tally = defaultdict(Counter)
    passed = defaultdict(lambda:[True,True])
    checks = set()
    for r in data:
        sid,owner,mode = r['id'],r['owner'],r['condition']
        assert (sid,owner,mode) not in checks
        checks.add((sid,owner,mode))
        ok = []
        for j,arm in enumerate(ARMS):
            hit = int(r[arm+'_success'])
            passed[sid][j] &= bool(hit)
            kind = r[arm+'_kind']
            tally[mode+'_'+arm].update([kind])
            tally[mode+'_'+arm]['stored_value'] += int(r[arm+'_value'])
            ok.append(hit)
        groups[mode+'_success'].append((sid,*ok))
        if mode=='absent':
            entry = (sid,*(r[arm+'_kind']=='session' for arm in ARMS))
            groups['unsupported_citation'].append(entry)
            if int(r['query_and_claims']):
                groups['eligible_unsupported_citation'].append(entry)
    assert len(checks)==768*2*3 and len(passed)==768
    groups['session_correct_all_conditions'] = [(sid,*ok) for sid,ok in passed.items()]
    return dict(counts=tally,paired={k:compare(v,70004) for k,v in groups.items()})


def main():
    from experiments.e37_planning.export import publish
    output = list(records())
    report = summarize(dict(zip(HEADER,row,strict=True)) for row in output)
    digest = publish(DOMAIN,HEADER,output)
    assert summarize(published(DOMAIN,digest)) == report
    report['manifest_sha256'] = digest
    report['protocol_sha256'] = hashlib.sha256((ROOT/'memory-control.md').read_bytes()).hexdigest()
    (ROOT/'memory-control.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['paired']['unsupported_citation'],flush=True)


if __name__=='__main__':
    main()
