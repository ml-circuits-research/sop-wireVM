"""Dialogue contracts on top of the unmodified VM. Text comes from validated readings only."""
from pathlib import Path
import csv
from .. import schema,VM,Refused
from ..sop import Wire,parse,serialize,REF,STR,ATOM
from ..twires import register

ROOT=Path(__file__).resolve().parents[2]
CONTRACT=ROOT/'archive/schemas/dialogue/dialogue.sop'
NAMES=schema.add_file(CONTRACT)+['tool.halt']
TYPES={w.get('of'):w.get('to') for w in parse(CONTRACT.read_text())
       if w.type=='core.slot' and w.get('of').startswith('tool.')}
with (ROOT/'worlds/dialogue/lexicon.csv').open() as f:
    KB={r['class']:set(r['values'].split()) for r in csv.DictReader(f)}
for entry in parse((ROOT/'worlds/editor/references.sop').read_text()):
    if entry.get('category')=='talk-reference' and entry.get('content') in ('speaker','listener'):
        KB.setdefault(entry.get('content'),set()).add(entry.get('name'))


def turn(sop,index,speaker):
    """One immutable author and addressee for the whole turn, including all clauses."""
    other={'user':'assistant','assistant':'user'}[speaker]
    message={}
    VM(ctxt=message,name=f'u{index}').remember(sop)
    if not message or any(v not in message for w in message.values() for _,v in w.refs()):
        raise ValueError('empty or open turn')
    header=Wire(f'u{index}', 'dialog.turn', [('speaker',ATOM,speaker),('listener',ATOM,other),
                ('index',ATOM,str(index))]+[('member',REF,k) for k in message])
    return [header,*message.values()]


class DialogueVM(VM):
    """Local state only. A successful final halt commits this branch through commit()."""
    def check(self,call):
        reason=super().check(call)
        if reason or call.type not in NAMES:
            return reason
        if call.type=='tool.halt':
            return None if self.proof.get('output',[None])[0]==call.get('answer') else 'only a spoken circuit can be returned'
        src=self.wmem[call.get('source')]
        if src.type!=TYPES[call.type]:
            return 'incompatible source'
        if self.trace and self.origin[src.id]!=self.trace[-1].id:
            return 'continue from the latest result'
        return None

    def fork(self):
        new=super().fork()
        new.ctxt=dict(self.ctxt)
        return new


def machine(kb,history,sop,index,speaker='user'):
    vm=DialogueVM(kb=kb,ctxt=dict(history),name=f'p{index}')
    vm.load(turn(sop,index,speaker))
    for key in ('greeting','thanks','leave'):
        vm.into_wmem(Wire('option.'+key,'dialog.choice',[('group',STR,key)]),'problem')
    return vm


def commit(vm,history):
    if not vm.halted or vm.answer_wire!=vm.proof['output'][0]:
        raise ValueError('incomplete turn')
    header=next(iter(vm.wmem.values()))
    if header.id in history or f"u{int(header.get('index'))+1}" in history:
        raise ValueError('duplicate turn')
    for wid in [header.id,*header.all('member')]:
        history[wid]=vm.wmem[wid]
    for w in vm.wmem.values():
        if w.type in ('dialog.record','dialog.ready'):
            key=header.id+'.'+w.type
            history[key]=Wire(key,w.type,list(w.slots))
    out=serialize([vm.wmem[k] for k in vm.proof['output']])
    for w in turn(out,int(header.get('index'))+1,header.get('listener')):
        history[w.id]=w
    if 'choice_resolver' in vm.kb:
        from . import open_turn
        revision=open_turn.record(vm,header)
        if revision:
            history[revision.id]=revision
    return out


def emit(vm,call,kind,**fields):
    w=Wire('d'+str(len(vm.trace)+1)+'.'+kind,'dialog.'+kind,[(k,STR,v) for k,v in fields.items()])
    vm.into_wmem(w,call.id)
    return w.id


def resolve(vm,call,src):
    matches=[]
    wires=[vm.wmem[i] for i in src.all('member')]
    clauses=[w for w in wires if w.type=='syntax.clause']
    for w in wires:
        if w.type!='syntax.nominal':
            continue
        roles=[role for role in ('speaker','listener') for v in w.all('dependent') if v.lower() in KB[role]]
        if len(roles)==1 and w.get('head'):
            matches.append((w,dict(owner=src.get(roles[0]),field=w.get('head').lower())))
    if len(matches)==1 and len(clauses)==1:
        subject,fields=matches[0]
        clause=clauses[0]
        if clause.get('form')=='interrogative':
            return [emit(vm,call,'query',**fields)]
        if (clause.get('form')=='declarative' and clause.get('subject')==subject.id
            and clause.get('verb','').lower() in KB['copula']
            and not any(v.lower() in KB['negation'] for w in wires for _,v in w.strings())):
            value=vm.wmem.get(clause.get('complement'))
            if value and value.type=='syntax.nominal' and len(list(value.strings()))==1 and value.get('head'):
                return [emit(vm,call,'claim',content=value.get('head'),**fields)]
    return [emit(vm,call,'missing',reason='unresolved')]


def draft(vm,call,group,text=None):
    if text is None:
        text=vm.kb['phrases'][group][0]
    return [emit(vm,call,'draft',group=group,text=text)]


def note(vm,call,src):
    row=emit(vm,call,'record',**dict(src.strings()))
    vm.wmem[row].slots.append(('source',REF,next(iter(vm.wmem))))
    return [row,*draft(vm,call,'confirm')]


def recall(vm,call,src):
    for w in reversed(list(vm.ctxt.values())):
        if w.type=='dialog.record' and all(w.get(k)==v for k,v in src.strings()):
            return [emit(vm,call,'row',origin=w.id,**dict(w.strings()))]
    return [emit(vm,call,'missing',reason='absent')]


def select(vm,call,src):
    return draft(vm,call,'value',src.get('content')+'.')


def appraise(vm,call,src):
    tokens={v.lower() for i in src.all('member') for _,v in vm.wmem[i].strings()}
    tones=[key for key in ('positive','negative') if KB[key] & tokens]
    if len(tones)==1 and not KB['negation'] & tokens:
        return [emit(vm,call,'tone',group=tones[0])]
    return [emit(vm,call,'missing',reason='uncertain')]


def vary(vm,call,src):
    group=src.get('group')
    texts=vm.kb['phrases'].get(group,[src.get('text')])
    used=[w.get('text') for w in vm.ctxt.values() if w.type=='dialog.ready' and w.get('group')==group]
    text=next((t for t in texts if t not in used),None)
    if text is None:
        text=max(texts,key=lambda t:used[::-1].index(t))
    return [emit(vm,call,'ready',group=group,text=text)]


def say(vm,call,src):
    row=vm.kb['certified'].get(src.get('text'))
    if not row:
        raise Refused('no certified realization')
    output={}
    VM(ctxt=output,name='answer').remember(row['sop'])
    for w in output.values():
        vm.into_wmem(w,call.id)
    vm.proof['output']=list(output)
    return list(output)


def run(vm,call):
    return OPERATIONS[call.type](vm,call,vm.wmem[call.get('source')])


OPERATIONS={'tool.resolve':resolve,'tool.note':note,'tool.recall':recall,'tool.select':select,
            'tool.appraise':appraise,'tool.vary':vary,'tool.say':say,
            'tool.social':lambda v,c,s:draft(v,c,s.get('group')),
            'tool.react':lambda v,c,s:draft(v,c,s.get('group')),
            'tool.clarify':lambda v,c,s:draft(v,c,'scope' if s.get('reason')=='absent' else 'clarify'),
            'tool.scope':lambda v,c,s:draft(v,c,'scope'),
            'tool.ask-about':lambda v,c,s:draft(v,c,'more')}
assert set(OPERATIONS)==set(TYPES)
for name in OPERATIONS:
    register(name,None,run,tier=3)


def assertion(text):
    return text.rstrip('.!?')+'.' if text else ''
