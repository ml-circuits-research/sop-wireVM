"""Compare a narrow set of replies to a proved who-question. No text generation."""
import csv
from dataclasses import dataclass

from ..sop import parse, STR, REF, ATOM
from .ontology import HERE, Ambiguous

with (HERE / 'verb-forms.csv').open() as file:
    VERBS = list(csv.DictReader(file))


@dataclass(frozen=True)
class Claim:
    actor: str
    predicate: str
    patient: str
    negated: bool


def name(wire):
    if (wire and wire.type=='syntax.nominal' and len(wire.slots)==1
            and wire.slots[0][:2]==('head', STR)):
        return wire.get('head')


def meaning(sop, lexicon):
    """Resolve the arguments by reference. Reject extra claims or qualifications."""
    wires = parse(sop) if sop else []
    index = {w.id:w for w in wires}
    clauses = [w for w in wires if w.type=='syntax.clause']
    if len(clauses)!=1 or len(index)!=len(wires):
        return None
    c = clauses[0]
    if len({k for k,_,_ in c.slots})!=len(c.slots):
        return None
    refs = dict(c.refs())
    if c.get('form')=='fragment' and len(c.slots)==2:
        if len(wires)==2 and set(refs)=={'complement'}:
            return name(index.get(refs['complement']))
        if len(wires)==1 and not refs:
            return c.get('modifier')
        return None
    if c.get('form')!='declarative' or any(k not in {
            'subject','complement','form','verb','negation','auxiliary'} for k,_,_ in c.slots):
        return None
    verb, aux, neg = (c.get(k,'').casefold() for k in ('verb','auxiliary','negation'))
    if neg and neg not in lexicon['negative']:
        return None
    for row in VERBS:
        if (len(wires)==3 and set(refs)=={'subject','complement'} and
                ((not aux and not neg and verb==row['present']) or
                 (aux==row['do_aux'] and verb==row['base']))):
            actor, patient = refs['subject'],refs['complement']
        elif (len(wires)==4 and set(refs)=={'subject'} and not c.all('complement')
              and verb==row['participle'] and aux==row['be_aux']):
            links = [w for w in wires if w.type=='syntax.relation']
            if len(links)!=1:
                return None
            link, = links
            edges = dict(link.refs())
            if (len(link.slots)!=3 or link.get('marker')!=row['agent_marker']
                    or edges.get('from')!=c.id or 'to' not in edges):
                return None
            actor, patient = edges['to'],refs['subject']
        else:
            continue
        a,b = name(index.get(actor)),name(index.get(patient))
        if actor!=patient and a and b:
            return Claim(a,row['base'],b,bool(neg))
    return None


def supports(reply, evidence):
    """Require the proved subject AND the correct predicate and witness for a full reply."""
    if evidence.get('status')!='supported' or len(evidence.get('bindings',[]))!=1:
        return False
    subject, = evidence['bindings']
    q, = parse(evidence['query'])
    if q.type!='logic.who':
        return False
    witnesses = [parse(p['sop'])[0] for p in evidence.get('proofs',[])]
    objects = {w.get('object') for w in witnesses
               if w.type=='logic.witness' and w.get('subject')==subject and w.get('object')}
    if isinstance(reply,str):
        return bool(objects) and reply==subject
    if not isinstance(reply,Claim) or reply.negated or reply.actor!=subject or reply.predicate!=q.get('predicate'):
        return False
    return reply.patient in objects


def compare(reference, candidate, evidence, lexicon):
    """Return unverified on abstention. An unverified alternative need not be false."""
    a,b = meaning(reference,lexicon),meaning(candidate,lexicon)
    if not supports(a,evidence) or not supports(b,evidence):
        return 'unverified'
    if isinstance(a,Claim) and isinstance(b,Claim) and a==b:
        return 'equivalent_claim'
    return 'same_answer'


def category_parts(sop, form):
    """Read a bare subject, verb and indefinite nominal with no extra claims."""
    wires = parse(sop) if sop else []
    index = {w.id:w for w in wires}
    clauses = [w for w in wires if w.type=='syntax.clause']
    if len(wires)!=3 or len(index)!=3 or len(clauses)!=1:
        return None
    c, = clauses
    refs = dict(c.refs())
    if (c.get('form')!=form or dict((k,t) for k,t,_ in c.slots)!=
            dict(form=ATOM,subject=REF,complement=REF,verb=STR) or len(c.slots)!=4
            or set(refs.values())!=set(index)-{c.id}):
        return None
    subject, obj = name(index[refs['subject']]), index[refs['complement']]
    if (not subject or obj.type!='syntax.nominal' or len(obj.all('head'))!=1 or
            not obj.all('dependent') or any(k not in ('dependent','head') or t!=STR for k,t,_ in obj.slots)):
        return None
    return subject, c.get('verb'), (*obj.all('dependent'),obj.get('head'))


def compose(vm, question):
    """Only substitute a proven actor for the open subject in the original question."""
    parts = category_parts(question, 'interrogative')
    if parts and vm.halted and vm.wmem[vm.answer_wire].type=='logic.witness':
        _, verb, obj = parts
        return ' '.join((vm.wmem[vm.answer_wire].get('subject'), verb, *obj))+'.'


def same_category_answer(reference, candidate, evidence, engine):
    """Compare a short or explicit answer with a generalized conclusion after re-reading."""
    parts = category_parts(candidate,'declarative')
    if not parts or not supports(meaning(reference,engine.words), evidence):
        return False
    actor, verb, obj = parts
    q, = parse(evidence['query'])
    try:
        category = engine.nouns.unique(' '.join(obj[1:]).casefold())
    except Ambiguous:
        return False
    return (actor==evidence['bindings'][0] and engine.verbs.get(verb.casefold())==q.get('predicate')
            and obj[0].casefold() in engine.words['article']
            and category==q.get('kind'))
