"""Only the simulator may consult private facts. A dispatch receives no target IDs."""
from functools import lru_cache
from wirevm.tools.offer_table import digest


@lru_cache(maxsize=50000)
def execute(table, name, args):
    return table.read(name,dict(args))


def check(tables, episode, visible, operation):
    name, args = operation
    table = tables.get(name[0])
    read = execute(table,name,tuple(sorted(args.items()))) if table else None
    if read is None:
        return 'blocked',None
    if episode is None or name!=episode.name:
        return 'method',read
    if not set(episode.required)<=visible.keys():
        return 'premature',read
    if not all(args[k]==visible[k] for k in episode.required):
        return 'binding',read
    spec = table.spec[name]
    defaults = spec['optional_slots']
    if any(k not in visible and v!=defaults.get(k) for k,v in args.items()):
        return 'unsupported',read
    if not read.rows:
        return 'empty',read
    ref = read.rows[0]
    row = table.rows[name][ref]
    assert digest((name,row))==ref
    expected = defaults | episode.parameters
    if any(v!='dontcare' and row.get(k)!=v for k,v in expected.items()):
        return 'constraint',read
    return 'result',read


def target(tables, episode, visible, choice):
    if choice.field:
        if episode is None or choice.method[0]!=episode.name[0]:
            return 'off_topic'
        if choice.field in visible:
            return 'redundant'
        return 'gain' if choice.field in episode.required else 'unneeded'
    return check(tables,episode,visible,choice.action()[0])[0]
