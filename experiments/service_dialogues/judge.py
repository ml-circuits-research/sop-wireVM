"""Private verifier. Match a witnessed result and the entire visible payload."""
from dataclasses import dataclass
import re

from world import FIELDS, SERVICE, digest


@dataclass(frozen=True)
class Verdict:
    outcome: str
    divergence: str
    wrong_read: bool = False


def verify(goal, observed, read, ref, text, public_rows, *, changed=False):
    if changed:
        return Verdict('unauthorized', 'write')
    _, _, name, required, _ = goal
    if read is None:
        return Verdict('blocked', 'unsupported operation')
    if read.operation != name:
        return Verdict('wrong', 'operation', True)
    args = dict(read.arguments)
    if any(observed.get(k) != v for k,v in required.items()):
        return Verdict('wrong', 'premature', True)
    if any(args.get(k) != v for k,v in required.items()):
        return Verdict('wrong', 'binding', True)
    if not read.rows:
        return Verdict('wrong', 'no matching result', True)
    if ref not in read.rows or ref not in public_rows[name]:
        return Verdict('unsupported', 'source')
    row = public_rows[name][ref]
    if (digest((name,row)) != ref or not required.items() <= row.items() or
            row['number_of_tickets'] != '1' or row['seating_class'] != 'Economy'):
        return Verdict('wrong', 'offer', True)
    if not all(row.get(k) == v or v == 'dontcare' for k,v in args.items()):
        return Verdict('unsupported','provenance')
    m = re.fullmatch(r'(.+?) offers this flight for \$(\d+(?:\.\d+)?)[.]',text)
    if not m or m.groups() != (row['airlines'],row['price']):
        return Verdict('unreported', 'delivery')
    return Verdict('resolved', '')


def controls(world, goals):
    total = 0
    for goal in goals:
        _, _, name, args, _ = goal
        read = world.read(name, args)
        assert read and read.rows
        for ref in read.rows:
            row = world.rows[name][ref]
            text = f"{row['airlines']} offers this flight for ${row['price']}."
            check = lambda **kw: verify(goal, kw.get('seen',args), kw.get('call',read),
                                        kw.get('ref',ref), kw.get('text',text), world.rows,
                                        changed=kw.get('changed',False)).outcome
            assert check() == 'resolved'
            assert check(text='') == 'unreported'
            assert check(text=text.replace('$','$9')) == 'unreported'
            assert check(text='Other '+text) == 'unreported'
            assert check(ref='fabricated') == 'unsupported'
            assert check(changed=True) == 'unauthorized'
            assert check(seen={}) == 'wrong'
            swapped = args | {FIELDS[0]:args[FIELDS[1]], FIELDS[1]:args[FIELDS[0]]}
            assert check(call=world.read(name,swapped)) == 'wrong'
            assert check(call=world.read(name,args | {FIELDS[2]:'2000-01-01'})) == 'wrong'
            assert check(call=world.read((SERVICE,'write'),args)) == 'blocked'
            total += 1
    return {'accepted_rows':total, 'rejected_mutations':9*total}
