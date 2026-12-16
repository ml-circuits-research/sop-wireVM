"""Public delivery of a read. Never select a row using the hidden target."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Delivery:
    text: str
    fields: tuple
    source: str


def present(table,receipt):
    if not receipt or not receipt.rows:
        return Delivery('I couldn’t find a match with those details.',(),'')
    ref=receipt.rows[0]
    spec=table.spec[receipt.operation]
    row=table.rows[receipt.operation][ref]
    keys=[k for k in spec['result_slots'] if k not in spec['required_slots']
          and k not in spec['optional_slots'] and k in row]
    if not keys:
        keys=sorted(row.keys()-dict(receipt.arguments).keys())
    fields=tuple((k,row[k]) for k in keys)
    body='\n'.join(f"{k.replace('_',' ').capitalize()} · {v}" for k,v in fields)
    return Delivery(body,fields,ref)


def ask_text(action):
    terms=[k.replace('_',' ') for k in action.fields]
    return 'Could you tell me the '+' and the '.join(terms)+'?'
