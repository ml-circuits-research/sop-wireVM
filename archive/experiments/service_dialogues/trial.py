"""Public text exchange, hidden client state, and final receipt evaluation."""
from dataclasses import dataclass
import json
from client import jobs, visible
from world import HERE, build, digest
import variation
from freeze import load, check
from judge import verify, controls, Verdict
from prefixes import files
from wirevm.tools.intervention import Kind

STYLES = ('protected','varied')
OFFER = '{airlines} offers this flight for $'+'{price}.'
FAIL = 'I could not verify an offer.'
CAP = 4


@dataclass
class Case:
    goal: tuple
    level: str
    style: str
    opening: str
    fallback: bool

    @property
    def key(self):
        return (self.goal[0],self.level,self.style)


def prepare():
    meta = json.loads((HERE/'frozen.json').read_text())
    world, goals, counts, _ = build()
    assert digest(goals)==meta['keys'] and counts==meta['service']
    assert digest((HERE/'protocol.md').read_text()) == meta['protocol']
    checks = controls(world,goals)
    rows = load('client',meta['manifests']['client'])
    cases = []
    for (_,g,level),row in zip(jobs(goals),rows,strict=True):
        original = check(g,level,row)
        alt = variation.opening(g,level,row['form'])
        for style,text in zip(STYLES,(original,alt)):
            cases.append(Case(g,level,style,text,bool(row['retry_reason'])))
    schema = next(batch for _,name,batch in files(('test',)) if name=='schema.json')
    return world,cases,schema,checks


def ask_text(act):
    if act.kind != Kind.REQUEST:
        raise ValueError('only requests are supported')
    fields = [k.replace('_',' ') for k in act.fields]
    return 'Could you give me the '+' and the '.join(fields)+'?'


def run(case, world, policy):
    """Only utterances and the assistant's own questions cross into the policy."""
    observed = visible(case.goal,case.level)
    turns = [(case.opening,dict(observed))]
    questions = []
    op = read = ref = None
    final = FAIL
    first = ''
    pending = None
    while True:
        op, ask = policy([t for t,_ in turns],questions.copy())
        if op is not None:
            name, args = op
            read = world.read(name,args)
            ref,final = world.present(read,OFFER)
            final = final or FAIL
            verdict = verify(case.goal,observed,read,ref,final,world.rows)
            break
        if ask is None:
            verdict = Verdict('stop','stop')
            break
        if len(questions)==CAP:
            pending = ask
            verdict = Verdict('budget','budget')
            break
        if ask.kind!=Kind.REQUEST:
            verdict = Verdict('blocked','unsupported act')
            break
        reply, sent = variation.reply(ask,case.goal,case.style)
        if not first and not sent.keys()-observed.keys():
            first = 'redundant' if sent else 'unrelated'
        assert sent.items() <= case.goal[3].items() and ask_text(ask)
        questions.append(ask)
        turns.append((reply,sent))
        observed.update(sent)
    return dict(key=case.key, turns=turns, questions=questions, operation=op, read=read, ref=ref,
                pending=pending, final=final, outcome=verdict.outcome, first=first or verdict.divergence,
                problem=verdict.divergence, error=verdict.wrong_read)
