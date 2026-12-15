"""Compose completed memory effects on a private snapshot.

Only effects with a verifiable contract can be composed. All other dialogue
operations retain the semantics of the original whole turn.
"""
from .. import VM,serialize
from ..sop import Wire
from . import dialogue


def scoped(circuits):
    merged={}
    for i,sop in enumerate(circuits):
        VM(ctxt=merged,name=f's{i}').remember(sop)
    return serialize(merged.values())


def one(vm,kind):
    if vm is None or not vm.halted:
        return None
    items=[w for w in vm.wmem.values() if w.type==kind]
    return items[0] if len(items)==1 else None


def is_read(vm,history):
    row=one(vm,'dialog.row')
    if not row:
        return False
    src=history.get(row.get('origin'))
    return bool(src and src.type=='dialog.record' and
                all(row.get(k)==v for k,v in src.strings()))


def compose(choose,circuits,index,prior):
    """Return the resulting context and ordered observations, or roll back the whole proposal."""
    if len(circuits)<2:
        return None
    history=dict(prior)
    operations=[]
    reads=[]
    for pos,sop in enumerate(circuits,index):
        vm=choose(scoped([sop]),pos,history)
        if vm is None or not vm.halted:
            return None
        header=next(iter(vm.wmem.values()))
        if header.id in history or header.get('speaker')!='user' or int(header.get('index'))!=pos:
            raise ValueError('inconsistent origin')
        write=one(vm,'dialog.record')
        read=is_read(vm,history)
        if bool(write)==read:
            return None
        for key in [header.id,*header.all('member')]:
            history[key]=vm.wmem[key]
        if write:
            if write.get('source')!=header.id:
                return None
            k=header.id+'.dialog.record'
            history[k]=Wire(k,write.type,list(write.slots))
        if read:
            reads.append(vm)
        operations.append(vm)
    # Assistant speech is committed only once, after every effect succeeds.
    selected=reads or operations[-1:]
    answers=[]
    for i,vm in enumerate(selected):
        ready=one(vm,'dialog.ready')
        if not ready:
            return None
        k=f'u{index}.ready.{i}'
        history[k]=Wire(k,ready.type,list(ready.slots))
        answers.append(serialize([vm.wmem[key] for key in vm.proof['output']]))
    output=scoped(answers)
    for w in dialogue.turn(output,index+len(circuits),'assistant'):
        history[w.id]=w
    return history,operations,selected,output
