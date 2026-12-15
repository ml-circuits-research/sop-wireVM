"""Use the same rVSS turns, owner extraction, reader and tool calls for both arms."""
import copy
import io
import json
from collections import Counter
from unittest.mock import patch
from encode import ROOT, panel, vectors
from experiments.e37_planning.export import publish
from experiments.e66_reactions.assemble_reactions import build
from intervals import compare
from wirevm import parse
from wirevm.tools import session, semantic
from wirevm.toolvss import ToolChat


def respond(bot, graph):
    branch = copy.copy(bot)
    branch.history = dict(bot.history)
    branch.kb = dict(bot.kb)
    branch.previous = list(bot.previous)
    text = branch.respond(dict(circuits=[graph]))['text']
    return text, branch.evidence


def main():
    records = panel()
    bank = vectors('memory')
    bot = ToolChat(io.BytesIO(build('e63')))
    graphs = dict(zip(bank,bot.reader.read(list(bank)),strict=True))
    outcomes = []
    trace = []
    counts = Counter()
    original_request = session.request
    for row in records:
        bot.reset()
        claims = []
        for i in range(4):
            text = row[f's{i}']
            graph = graphs[text]
            header = 'u'+str(bot.index)
            bot.respond(dict(circuits=[graph]))
            claim = session.claim(parse(graph),bot.history[header]) if graph else None
            claims.append((claim,bank[text]))
        pair = []
        for owner in ('user','assistant'):
            q = row[owner+'_question']
            graph = graphs[q]
            pos = int(row[owner+'_turn'])
            source = 'u'+str(2*pos)
            value = row[owner+'_value']
            expected = value+'.'
            field = row['field']
            def matched(wires,turn):
                request = original_request(wires,turn)
                return semantic.closest_field(request,bank[q],reversed(claims))
            # Both branches begin with identical facts and assistant replies.
            before = respond(bot,graph)
            with patch.object(session,'request',matched):
                after = respond(bot,graph)
            def exact(result):
                answer, evidence = result
                return bool(answer==expected and evidence and evidence[0]==source and
                            evidence[1] in bot.history[source].all('member') and evidence[2:]==(owner,field))
            original, vector = exact(before), exact(after)
            pair.append((original,vector))
            valid = claims[pos][0]
            has_fact = bool(valid and (valid['owner'],valid['field'],valid['value'])==(owner,field,value))
            request = original_request(parse(graph),bot.history[source]) if graph else None
            has_request = bool(request and request[0]==owner)
            enough = has_fact and has_request
            counts.update(questions=1,read=bool(graph),claim=has_fact,request=has_request,both=enough,
                          original=original,vector=vector,original_nonmatching_evidence=bool(before[1] and not original),
                          vector_nonmatching_evidence=bool(after[1] and not vector))
            trace.append([row['id'],owner,int(has_fact),int(has_request),before[0],after[0],
                          int(original),int(vector),*(('|'.join(e) if e else '') for e in (before[1],after[1]))])
        outcomes.append((row,all(p[0] for p in pair),all(p[1] for p in pair)))
    summary = dict(counts=counts)
    for name, group in [('all',outcomes)]+[(f'inverted{a}_synonym{b}',
            [r for r in outcomes if r[0]['inverted']==str(a) and r[0]['synonym']==str(b)])
            for a in (0,1) for b in (0,1)]:
        summary[name] = compare(((r['id'],old,new) for r,old,new in group),70001)
    summary['fields'] = compare(((r['field'],old,new) for r,old,new in outcomes),70001)
    summary['manifest_sha256'] = publish('toolVSS/semantic-recall-v1',
        ['id','owner','claim','request','original','vector','original_exact','vector_exact',
         'original_evidence','vector_evidence'],trace)
    (ROOT/'memory.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(counts,summary['all'],summary['fields']['delta'],flush=True)


if __name__=='__main__':
    main()
