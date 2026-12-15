"""One legal menu for conversation, session records and external results."""
from .options import ChoiceVM
from .route import RouteVM
from .dialogue import turn
from ..sop import Wire, STR

NAMES=sorted('tool.'+name for name in (
    'resolve','note','recall','select','clarify','options','pick','inspect','reuse','lookup',
    'disambiguate','vary','say','halt'))


class ToolVM(RouteVM,ChoiceVM):
    def check(self,call):
        reason=super().check(call)
        if reason:
            return reason
        if call.type in ('tool.resolve','tool.options','tool.inspect'):
            if self.trace or self.origin[call.get('source')]!='problem':
                return 'requires the current message'
            if call.type=='tool.inspect' and not any(w.type=='dialog.entry' for w in self.ctxt.values()):
                return 'no attached results'
        return None


def attach(catalog,visible):
    entries={}
    for key,field in visible:
        row=catalog[key]
        if key in entries or field not in ('address','city'):
            raise ValueError('invalid current results')
        entries[key]=Wire(key,'dialog.entry',[('name',STR,row['name']),('field',STR,field),('content',STR,row[field])])
    return entries


def begin(kb,sop,index=2,history=None,entries=None,previous=(),machine=ToolVM):
    vm=machine(kb=kb,ctxt={**(history or {}),**(entries or {})},name=f'p{index}')
    vm.load(turn(sop,index,'user'))
    for offset,earlier in enumerate(reversed(previous),1):
        if earlier:
            for w in turn(earlier,index-offset,'assistant' if offset%2 else 'user'):
                vm.into_wmem(w,'history')
    return vm
