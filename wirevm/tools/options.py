"""Supply complete checked alternatives before scoring. Never admit facts or actions here."""
from .. import schema,VM,Refused
from ..sop import STR,REF,Wire,parse
from ..twires import register
from .dialogue import DialogueVM,ROOT,turn,emit

contract=ROOT/'schemas/tools/options.sop'
NAMES=schema.add_file(contract)+['tool.say','tool.halt']
types={w.get('of'):w.get('to') for w in parse(contract.read_text()) if w.type=='core.slot' and w.get('of').startswith('tool.')}


class ChoiceVM(DialogueVM):
    def check(self,call):
        reason=super().check(call)
        if reason:
            return reason
        if call.type in types:
            src=self.wmem[call.get('source')]
            if src.type!=types[call.type]:
                return 'wrong input type'
            if call.type=='tool.options' and (self.trace or self.origin[src.id]!='problem'):
                return 'offer once on the current message'
            if call.type=='tool.pick' and (len(self.trace)!=1 or self.origin[src.id]!=self.trace[0].id):
                return 'select only a returned option'
        return None


def start(bank,current,previous=()):
    vm=ChoiceVM(kb=bank)
    vm.load(turn(current,2,'user'))
    for offset,sop in enumerate(reversed(previous),1):
        if sop:
            for wire in turn(sop,2-offset,'assistant' if offset%2 else 'user'):
                vm.into_wmem(wire,'history')
    return vm


def options(vm,call):
    made=[]
    items=vm.kb['options']
    for i,(group,text) in enumerate(items):
        if group=='value' or text not in vm.kb['phrases'][group]:
            raise Refused('not a language variant')
        wires={}
        key=f'opt{i}'
        VM(ctxt=wires,name=key).remember(vm.kb['certified'][text]['sop'])
        for w in wires.values():
            vm.into_wmem(w,call.id)
            made.append(w.id)
        item=Wire(key,'dialog.option',[('group',STR,group)]+[('member',REF,x) for x in wires])
        vm.into_wmem(item,call.id)
        vm.proof[key]=text
        made.append(key)
    return made


def pick(vm,call):
    key=call.get('source')
    return [emit(vm,call,'ready',group=vm.wmem[key].get('group'),text=vm.proof[key])]


register('tool.options',None,options,tier=3)
register('tool.pick',None,pick,tier=3)
