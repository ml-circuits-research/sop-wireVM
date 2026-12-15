"""Replay E70 sessions and matched removal controls with one acceptance gate."""
import io
import json
from unittest.mock import patch

from bootstrap import published
from encode import ROOT as E70, panel
from memory import respond
from memory_control import DOMAIN, OWNERS, fixture, score
from experiments.e66_reactions.assemble_reactions import build
from wirevm import parse
from wirevm.tools import session
from wirevm.tools.brain_similarity import choose
from wirevm.toolvss import ToolChat
from paired import ARMS, THRESHOLD, measure, store
from stars71 import Bank


def history(bot, lines, kept, graphs):
    bot.reset()
    claims = []
    for i in kept:
        text = lines[i]
        graph = graphs[text]
        header = 'u'+str(bot.index)
        bot.respond(dict(circuits=[graph]))
        claims.append((session.claim(parse(graph),bot.history[header]),text))
    return claims[::-1]


def replay(bot, question, graph, claims, bank, request):
    for arm in ARMS:
        def similarity(field,key,text):
            if arm=='A':
                return float(key==field)
            return bank.cosine(arm,question,text)
        chosen, nearest, sim = choose(request, claims, similarity, THRESHOLD)
        if not request:
            result = respond(bot,graph)
        elif chosen:
            with patch.object(session,'request',return_value=chosen):
                result = respond(bot,graph)
        else:
            # Keep the original field and the same evidence path as a failed exact lookup.
            miss = dict(owner=request[0],field=request[1],status='absent')
            with patch.object(session,'lookup',return_value=miss):
                result = respond(bot,graph)
        yield arm,result,nearest,sim,chosen


def main():
    digest = json.loads((E70/'memory-control.json').read_text())['manifest_sha256']
    earlier = {(r['id'],r['owner'],r['condition']):r for r in published(DOMAIN,digest)}
    bot = ToolChat(io.BytesIO(build('e63')))
    bank = Bank('memory')
    graphs = dict(zip(bank.ids,bot.reader.read(list(bank.ids)),strict=True))
    assert all(graphs.values()) and bot.reader.fresh==0
    trace, outcomes, controls, ranks, wrong = [],[],{'present':[],'absent':[]},[],[]
    for row in panel():
        sid = row['id']
        both = [True]*5
        for owner in OWNERS:
            lines,values,target,other = fixture(row,owner)
            question = row[owner+'_question']
            eligible = earlier[sid,owner,'full']['query_and_claims']=='1'
            for mode,drop in [('full',None),('present',other),('absent',target)]:
                if mode!='full' and not eligible:
                    continue
                kept = [i for i in range(4) if i!=drop]
                old = earlier[sid,owner,mode]
                assert old['query_and_claims']==str(int(eligible))
                claims = history(bot,lines,kept,graphs)
                request = session.request(parse(graphs[question]),bot.history['u0'])
                if mode=='full':
                    assert eligible==bool(request and request[0]==owner and all(
                        claims[3-i][0] and claims[3-i][0]['owner']==owner and claims[3-i][0]['positive']
                        and claims[3-i][0]['value'].lower()==values[i] for i in (target,other)))
                record = [sid,owner,mode,old['omitted'],int(eligible),row['field'],row['synonym'],row['inverted']]
                hits, ranking, errors = [],[],[]
                for j,(arm,result,near,sim,pick) in enumerate(replay(bot,question,graphs[question],claims,bank,request)):
                    fields = score(bot,row,owner,mode,kept,values,target,result)
                    if arm=='A':
                        assert fields[:3]==[old['original_'+key] for key in ('text','evidence','kind')]
                        assert fields[-1]==int(old['original_success'])
                    record.extend([near,sim,int(bool(pick)),*fields])
                    ranking.append(near==row['field'])
                    errors.append(fields[2]=='session' and not fields[-1])
                    hits.append(fields[2]=='session' if mode=='absent' else fields[-1])
                    if mode=='full':
                        both[j] &= bool(fields[-1])
                trace.append(record)
                if mode=='full':
                    wrong.append([sid,*errors])
                    if eligible:
                        ranks.append((row,[sid,*ranking]))
                else:
                    controls[mode].append([sid,*hits])
        outcomes.append((row,[sid,*both]))
    assert len(outcomes)==768 and len(ranks)==len(controls['absent'])==len(controls['present'])==384
    results = {'all':measure([r for _,r in outcomes],70001),
               'fields':measure([[row['field'],*r[1:]] for row,r in outcomes],70001),
               'wrong_citations':measure(wrong,70001)}
    for inv in ('','0','1'):
        for syn in ('','0','1'):
            if inv or syn:
                group = [r for row,r in outcomes if (not inv or row['inverted']==inv) and (not syn or row['synonym']==syn)]
                results['inverted'+(inv or 'Any')+'_synonym'+(syn or 'Any')] = measure(group,70001)
    for syn in ('0','1'):
        results['rank_synonym'+syn] = measure([r for row,r in ranks if row['synonym']==syn],70001)
    for k,items in controls.items():
        results[k] = measure(items,70004)
    header = ['id','owner','condition','omitted','eligible','field','synonym','inverted']+[
        a+'_'+k for a in ARMS for k in ('nearest','score','accepted','text','evidence','kind','stored','success')]
    store('recall',results,header,trace,threshold=THRESHOLD)


if __name__=='__main__':
    main()
