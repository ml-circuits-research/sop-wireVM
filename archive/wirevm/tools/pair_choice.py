"""Experimental field-neutral choice between answering and one clarification."""
import numpy as np

from .destinations import resolve


def coordinates(axes, records, goals):
    """A local comparison independent of field names and of row order."""
    a, b = records
    return np.array([(k in goals, int(bool(a.get(k))) + int(bool(b.get(k))),
                      bool(a.get(k)) and a[k] == b.get(k)) for k in axes], dtype=np.float32)


def select(weights, axes, records, goals):
    """Empty string means answer. Execution still has to validate all leaves."""
    if not goals:
        return None
    x = coordinates(axes, records, goals)
    h = np.maximum(0, x @ weights['input'] + weights['bias'])
    context = h.max(0)
    fields = h @ weights['ask']
    answer = context @ weights['answer'] + weights['offset']
    winner = int(np.argmax(np.r_[answer, fields]))
    return axes[winner-1] if winner else ''


def outcomes(axes, records, goals):
    """Successful shortest moves, computed by replaying the two possible choices."""
    def solved(rows):
        return len(resolve(rows, goals)) == len(goals)
    if solved(records):
        return ('',)
    def supports(k):
        options = {r.get(k) for r in records}
        return (len(options)==2 and all(options)
                and all(solved([r for r in records if r[k]==v]) for v in options))
    return tuple(k for k in axes if k not in goals and supports(k))
