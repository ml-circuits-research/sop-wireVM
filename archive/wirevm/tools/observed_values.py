"""Only for deriving training signals from observations in different notations."""
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from functools import lru_cache
import re

from .destinations import compatible

# Collapse only explicit measurements. Do not treat a bare integer, a year,
# the tail of an identifier, or a time without an explicit half day as a reply.
_DECIMAL = r'[+-]?(?:0|[1-9][0-9]*)\.[0-9]+'
_CLOCK = re.compile(r'([01]?[0-9]|2[0-3]):([0-5][0-9])')
_NUMBER = re.compile(r'(?<![\w+./:-])(?<![0-9],)' + _DECIMAL + r'(?!\w|[.,:/-][0-9])')
_EXPLICIT = re.compile(r'(?<![\w+./:-])([0-9]{1,2}:[0-5][0-9])\s*([ap]\.?(?:m)\.?)\b',
                       re.IGNORECASE)


@lru_cache(maxsize=65536)
def observed_key(value):
    """Canonical equality keys for supported scalar result strings."""
    if re.fullmatch(_DECIMAL, value):
        return 'decimal', Decimal(value)
    clock = _CLOCK.fullmatch(value)
    if clock:
        return 'minute', 60*int(clock[1])+int(clock[2])
    return None


def evidence(text):
    for match in _NUMBER.finditer(text):
        yield 'decimal', Decimal(match[0])
    for match in _EXPLICIT.finditer(text):
        try:
            clock = datetime.strptime(match[1]+match[2].replace('.', ''), '%I:%M%p')
        except ValueError:
            continue
        yield 'minute', 60*clock.hour+clock.minute


def additional(obs, axes, reply):
    """Only unambiguous role evidence. Never choose a record or a user-facing value."""
    keys = set(evidence(reply))
    if not keys:
        return {}
    owners = defaultdict(set)
    for row in compatible(obs['rows'], obs['visible'], axes):
        for k, v in row.items():
            if k in axes and isinstance(v,str):
                tag = observed_key(v)
                if tag in keys:
                    owners[tag].add(k)
    known = {k for k, _ in obs['visible']}
    return {k:tag[0] for tag, fields in owners.items() if len(fields)==1
            for k in fields if k not in known}


def redirected(obs, reply, subsequent, targets):
    """Training attribution only. Reuse requires an actual argument on the same service."""
    used = {k for service, arguments in subsequent if service == obs['service']
            for k, v in arguments.items() if k in targets and v
            and any(r.get(k) == v for r in obs['rows'])}
    return set(targets) if '?' in reply else set(), used
