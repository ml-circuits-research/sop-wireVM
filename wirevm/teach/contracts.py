"""Domain-independent declaration checks and causal demonstration replay."""

from collections import Counter
from importlib import import_module
from pathlib import Path

from ..sop import Wire, parse
from ..twires import TWIRES, KINDS


def inspect_contract(paths, plugins=(), names=()):
    """Check the selected wire types in a contract bundle against live providers."""
    for plugin in plugins:
        import_module(plugin)
    records = [w for path in paths for w in parse(Path(path).read_text())]
    types = {}
    slots = {}
    params = {}
    for w in records:
        owner = w.get('of')
        if w.type == 'core.type':
            if not owner or owner in types:
                raise ValueError(f'duplicate or absent declaration {owner}')
            types[owner] = w.get('extends')
        elif w.type == 'core.slot':
            key = (owner, w.get('key'))
            if key in slots:
                raise ValueError(f'duplicate slot {key}')
            slots[key] = w
        elif w.type == 'tool.param':
            params.setdefault(w.get('twire'), []).append(w)
    selected = list(names) or list(types)
    if not selected:
        raise ValueError('empty schema')
    report = {}
    for name in selected:
        if name not in types:
            raise ValueError(f'undeclared type {name}')
        chain = []
        parent = name
        while parent in types:
            if parent in chain:
                raise ValueError(f'cyclic type hierarchy for {name}')
            chain.append(parent)
            parent = types[parent]
        fields = {k: s for (t, k), s in slots.items() if t in chain}
        action = 'tool.call' in [*chain, parent] and name != 'tool.call'
        entry = dict(action=action, parent=types[name], fields=sorted(fields))
        if action:
            rows = sorted(params.get(name, []), key=lambda w: int(w.get('position')))
            spec = [(w.get('key'), w.get('accepts')) for w in rows]
            if len(set(k for k, _ in spec)) != len(spec):
                raise ValueError(f'{name} repeated parameter')
            for i, (w, (key, kind)) in enumerate(zip(rows, spec), 1):
                if int(w.get('position')) != i or kind not in KINDS:
                    raise ValueError(f'{name} invalid parameter {key}')
                if key not in fields or 'ref' not in fields[key].all('kind'):
                    raise ValueError(f'{name} missing reference slot {key}')
            required = {k for k,s in fields.items() if s.get('required') == 'true'}
            if required - {k for k, _ in spec}:
                raise ValueError(f'{name} missing required parameters')
            runtime = TWIRES.get(name)
            if not runtime or not callable(runtime.run) or list(runtime.params) != spec:
                raise ValueError(f'{name} provider missing or disagrees with contract')
            entry['parameters'] = spec
        elif name in params:
            raise ValueError(f'{name} declares parameters without a tool.call parent')
        report[name] = entry
    return report


def execute(vm, program):
    """Run real calls in order on a fresh transaction. The caller owns commit and effect checks."""
    if not program:
        raise ValueError('empty program')
    for call in program:
        provider = TWIRES.get(call.type)
        if not provider:
            raise ValueError(f'unregistered action {call.type}')
        if (len(call.slots) != len(call.refs()) or
                Counter(k for k,_ in call.refs()) != Counter(k for k,_ in provider.params)):
            raise ValueError(f'{call.type} malformed arguments')
        for key, ref in call.refs():
            if ref not in vm.wmem:
                raise ValueError(f'{call.type}.{key} references unavailable {ref}')
        current = Wire(call.id, call.type, list(call.slots))
        outputs = vm.step(current)
        if current.id != call.id or any(key not in vm.wmem for key in outputs):
            raise ValueError(f'{call.type} trace diverged')
    return vm
