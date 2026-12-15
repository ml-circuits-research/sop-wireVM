"""Diagnostic only. Cross absent fields, inverted assertions and new question forms on E66."""
import copy,csv,io,json,itertools
from pathlib import Path
from collections import Counter,defaultdict
from wirevm import parse
from wirevm.toolvss import ToolChat
from wirevm.tools import session
from experiments.e66_reactions.assemble_reactions import build

ROOT=Path(__file__).resolve().parent
FIELDS='mentor coach supervisor dentist neighbor editor tutor photographer designer accountant'.split()
STATEMENTS=['{p} {f} is {v}.','{v} is {pl} {f}.','{v} works as {pl} {f}.']
REQUESTS=['Do you remember {pl} {f}?','Who is {pl} {f}?','Can you remind me who {pl} {f} is?']
VALUES='Nina Oscar Alice Theo Ella Lucas Marcus Luca Felix Ben Eric Isabel Sam Amelia Victor John Arthur Emma Lily Adam'.split()


def cases():
    assert not set(FIELDS)&set().union(*session.FORMS.values())
    for (i,field),flip,s,q in itertools.product(enumerate(FIELDS),range(2),range(3),range(3)):
        parts=[]
        for k,owner in enumerate(['user','assistant']):
            p=['My','Your'][k]
            value=VALUES[2*i+(k^flip)]
            fields=dict(p=p,pl=p.lower(),f=field,v=value)
            parts.append((owner,value,STATEMENTS[s].format(**fields),REQUESTS[q].format(**fields)))
        yield field,flip,s,q,parts


def run():
    bot=ToolChat(io.BytesIO(build('e63')))
    texts=sorted({t for *_,parts in cases() for _,v,f,q in parts for t in [f,q,v+'.']})
    cache=dict(zip(texts,bot.reader.read(texts,jobs=8,chunk=36),strict=True))
    counts=defaultdict(Counter)
    with (ROOT/'unlisted.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['field','swap','statement_form','question_form','owner','statement','question','gold','actual',
                    'input_read','claim_decoded','request_decoded','selected','text_match','source_match','exact'])
        for field,flip,s,q,parts in cases():
            bot.reset()
            claims={}
            for owner,value,t,ask in parts:
                claims[owner]='u'+str(bot.index)
                bot.respond(dict(circuits=[cache[t]]))
            c=counts[f'{s}/{q}']
            c['sessions']+=1
            hits=[]
            for owner,value,t,ask in parts:
                a,b=cache[t],cache[ask]
                claim=session.claim(parse(a),bot.history[claims[owner]]) if a else None
                request=session.request(parse(b),bot.history[claims[owner]]) if b else None
                branch=copy.copy(bot)
                branch.history=dict(bot.history)
                branch.kb=dict(bot.kb)
                answer=branch.respond(dict(circuits=[b]))['text']
                source=branch.evidence
                valid_claim=bool(claim and (claim['owner'],claim['field'],claim['value'])==(owner,field,value))
                citation=bool(source and source[0]==claims[owner] and source[1] in bot.history
                              and source[1] in bot.history[source[0]].all('member') and source[2:]==(owner,field))
                success=answer==value+'.' and citation
                hits.append(success)
                flags=dict(input_read=bool(a and b),claim_decoded=valid_claim,request_decoded=request==(owner,field),
                           selected=branch.explanation.get('act')=='@consult',text_match=answer==value+'.',
                           source_match=citation,exact=success)
                c.update(flags)
                c['questions']+=1
                w.writerow([field,flip,s,q,owner,t,ask,value+'.',answer,*map(int,flags.values())])
            c['both']+=all(hits)
    info=dict(statement_forms=STATEMENTS,question_forms=REQUESTS,reader=bot.reader.cache_key,
              model='toolVSS-e66-e63',cases=counts)
    (ROOT/'unlisted.json').write_text(json.dumps(info,indent=2)+'\n')
    for k,c in counts.items():
        print(k,c['input_read'],c['claim_decoded'],c['request_decoded'],c['both'],flush=True)


if __name__=='__main__':
    run()
