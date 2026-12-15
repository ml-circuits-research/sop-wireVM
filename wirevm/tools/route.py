"""Read-only execution. All three follow-up operations compete even when one would fail."""
from .. import schema,Refused
from ..sop import Wire,STR,REF,parse
from ..twires import register
from .dialogue import DialogueVM,ROOT,turn,emit

contract=ROOT/'schemas/tools/route.sop'
NAMES=schema.add_file(contract)+['tool.say','tool.halt']
types={w.get('of'):w.get('to') for w in parse(contract.read_text()) if w.type=='core.slot' and w.get('of').startswith('tool.')}


class RouteVM(DialogueVM):
    def check(self,call):
        reason=super().check(call)
        if not reason and call.type in types:
            src=self.wmem[call.get('source')]
            if src.type!=types[call.type] or (self.trace and self.origin[src.id]!=self.trace[-1].id):
                return 'requires a current result of the declared type'
            if src.type=='dialog.view' and self.kb.get('require_available'):
                from . import open_turn
                if not open_turn.available(self,call):
                    return 'operation unavailable on this view'
        return reason


def begin(kb,sop,visible):
    vm=RouteVM(kb=kb)
    vm.load(turn(sop,2,'user'))
    for key,field in visible:
        row=kb['catalog'][key]
        vm.ctxt[key]=Wire(key,'dialog.entry',[('name',STR,row['name']),('field',STR,field),('content',STR,row[field])])
    return vm


def inspect(vm,call):
    header=vm.wmem[call.get('source')]
    fields=[v.casefold() for i in header.all('member') for v in vm.words_of(i) if v.casefold() in vm.kb['fields']]
    entries={k:v for k,v in vm.ctxt.items() if v.type=="dialog.entry"}
    if 'choice_resolver' in vm.kb:
        from . import open_turn
        view=open_turn.resolve(vm,header,entries)
        if not view:
            raise Refused('no supported request or reference')
        entries={k:entries[k] for k in view['keys']}
        fields=[view['field']]
        vm.proof['inspection']=view
    if len(fields)!=1 or not vm.ctxt:
        raise Refused('requires one field and a prior result')
    for entry in entries.values():
        vm.into_wmem(entry,call.id)
    view=emit(vm,call,'view',request=fields[0])
    vm.wmem[view].slots.extend(('item',REF,k) for k in entries)
    return [*entries,view]


def respond(vm,call):
    view=vm.wmem[call.get('source')]
    keys=view.all('item')
    field=view.get('request')
    if call.type=='tool.disambiguate':
        text=vm.kb['clarify']
    else:
        if len(keys)!=1:
            raise Refused('ambiguous record')
        row=vm.wmem[keys[0]]
        if call.type=='tool.reuse':
            if row.get('field')!=field:
                raise Refused('field is absent')
            value=row.get('content')
        else:
            value=vm.kb['catalog'][keys[0]][field]
        text=value+'.'
        vm.proof['source']=(keys[0],field)
    return [emit(vm,call,'ready',group='result',text=text)]


for name in types:
    register(name,None,inspect if name=='tool.inspect' else respond,tier=3)
