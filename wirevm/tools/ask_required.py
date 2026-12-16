"""Two generic controls over the current policy's public nominations."""
from collections import Counter

from .destinations import terms
from .discourse import surface
from .intervention import Act
from .joint_transition import bind
from .value_frames import spans


def single_value(text, sop, year):
    """An explicit single-field question licenses one whole short answer."""
    tokens = surface(text)
    if not tokens or Counter(tokens) - Counter(terms(sop)[0]):
        return None
    for (start, end), _, value in spans(tokens, year):
        if start == 0 and end == len(tokens):
            return value
    return text.rstrip('.')


def first_read(view, opening):
    return next((d.projection.contract for d in view.project([opening]).decisions
                 if not d.projection.contract.transactional), None)


def required(view, contract, messages, own, explicit):
    if contract is None:
        return None, None
    policy = view.policy
    machine = policy.base.policy.dialogue.interpreter
    if explicit:
        values = {}
        for question, (text, sop) in zip(own, messages[1:], strict=True):
            value = single_value(text, sop, policy.base.evidence.origin.year)
            if value is not None:
                values[question.fields[0]] = value
    else:
        history = []
        for text, sop in messages:
            if history:
                history.append(('', None, None))
            history.append((text, sop, None))
        d, _ = bind(policy, history, machine.context(history), contract, None)
        values = {k:v for k,v in d.values.items() if k in contract.required}
    for k in contract.required:
        if k not in values:
            return None, Act.ask(contract.service, [k])
    return (contract.name, values), None
