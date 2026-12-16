"""Carry an executed clarification across a turn, with no synthesized user claim."""
from .. import schema,serialize
from ..sop import Wire,REF,ATOM,STR
from . import conversation,dialogue,feeling
from .choice_reference import WORDS,Resolver

schema.add_file(dialogue.ROOT/'schemas/tools/open-turn.sop')


def prior(vm,header,keys):
    # Expire implicitly on unrelated, failed or unread turns. Reattachment changes
    # the snapshot identity even when the provider reuses names and public ids.
    last = int(header.get('index'))-1
    prev = vm.ctxt.get(f'u{last}.issue')
    if (not prev or prev.type!='dialog.issue' or prev.get('reply')!=f'u{last}'
            or prev.get('snapshot')!=str(vm.kb['snapshot']) or prev.all('item')!=keys):
        return None
    for role,speaker in [('question','assistant'),('request','user'),('reply','assistant')]:
        turn = vm.ctxt.get(prev.get(role))
        if not turn or turn.type!='dialog.turn' or turn.get('speaker')!=speaker:
            return None
    if vm.ctxt[prev.get('question')].get('listener')!=header.get('speaker'):
        return None
    return prev


def resolve(vm,header,entries):
    """One projection for both the routing evidence and the actual inspect call."""
    if header.get('speaker')!='user' or not entries:
        return None
    keys = list(entries)
    old = prior(vm,header,keys)
    parts = conversation.clauses(vm.wmem,header)
    wires = [w for part in parts for w in part]
    words = [v.casefold() for w in wires for _,v in w.strings()]
    fields = [v for v in words if v in vm.kb['fields']]
    if len(fields)>1 or set(words) & (feeling.SCOPE['negation']|WORDS['cancel']):
        return None
    if old:
        names = [w.get('name') for w in entries.values()]
        ref = vm.kb['choice_resolver'].select([serialize(part) for part in parts],names,['REQUEST'])
        if ref is not None:
            return dict(keys=[keys[ref['position']]],field=fields[0] if fields else old.get('field'),
                        previous=old.id,evidence=header.id,reference=ref)
    if not fields or len(parts)!=1 or not any(
            w.get('form') in ('interrogative','fragment') for w in wires):
        return None
    # A fresh field question can reuse the current referent only when no other
    # nominal head, owner or alternative has been supplied.
    if old and old.get('selected'):
        from .followup import ROLES
        allowed = ROLES['open']|ROLES['pronoun']|set(fields)
        if (set(words) & (feeling.SCOPE['speaker']|feeling.SCOPE['listener'])
                or any(w.get('head','').casefold() not in allowed for w in wires if w.get('head'))
                or any(w.get('dependent') and set(v.casefold() for v in w.all('dependent'))-ROLES['plain']
                       for w in wires)):
            return None
        return dict(keys=[old.get('selected')],field=fields[0],previous=old.id,evidence=old.get('evidence'))
    return dict(keys=keys,field=fields[0])


def record(vm,header):
    """Called only from commit after tool.say and tool.halt succeeded on the chosen branch."""
    if header.get('speaker')!='user':
        return None
    entries = [k for k,w in vm.ctxt.items() if w.type=='dialog.entry']
    if len(entries)<2:
        return None
    index = int(header.get('index'))
    reply = f'u{index+1}'
    result = vm.proof.get('inspection')
    old = prior(vm,header,entries)
    operations = [c.type for c in vm.trace]
    slots = [('reply',REF,reply),('snapshot',ATOM,str(vm.kb['snapshot']))]
    slots.extend(('item',STR,k) for k in entries)
    if result and 'tool.disambiguate' in operations and result['keys']==entries:
        slots.extend([('phase',ATOM,'open'),('request',REF,header.id),('question',REF,reply),
                      ('field',STR,result['field'])])
    elif old:
        slots.extend([('request',REF,old.get('request')),('question',REF,old.get('question')),
                      ('previous',REF,old.id)])
        if (result and result.get('previous')==old.id and len(result['keys'])==1
                and vm.proof.get('source')==(result['keys'][0],result['field'])
                and any(op in operations for op in ('tool.reuse','tool.lookup'))):
            slots.extend([('phase',ATOM,'selected'),('field',STR,result['field']),
                          ('selected',STR,result['keys'][0]),('evidence',REF,result['evidence'])])
        elif (old.get('phase')=='open' and vm.proof.get('act','').startswith('self-')
              and any(vm.wmem[i].get('form')=='interrogative' for i in header.all('member'))
              and not {v.casefold() for i in header.all('member') for v in vm.words_of(i)} & WORDS['cancel']):
            slots.extend([('phase',ATOM,'aside'),('field',STR,old.get('field'))])
        else:
            return None
    else:
        return None
    return Wire(reply+'.issue','dialog.issue',slots)


def available(vm,call):
    """Optional diagnostic. Remove calls whose preconditions fail on the public view."""
    view = vm.wmem[call.get('source')]
    items = view.all('item')
    if call.type=='tool.disambiguate':
        return len(items)>1
    if len(items)!=1:
        return False
    return call.type!='tool.reuse' or vm.wmem[items[0]].get('field')==view.get('request')
