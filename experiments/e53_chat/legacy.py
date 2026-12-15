"""Frozen E53 baseline, imported only for the coverage and reviewer comparisons."""
from wirevm.tools import focus


def tense(clause):
    verbs = [v.casefold() for v in clause.all('auxiliary') + [clause.get('verb')]]
    if set(verbs) & focus.WORDS['future']:
        return 'future'
    if verbs[0] in focus.WORDS['past'] or verbs[0].endswith('ed'):
        return 'past'
    return 'present'


def event(sentence):
    return focus.anchor(sentence, tense, {'at', 'on', 'in'})


def eligible(wires, act):
    words = focus.tokens(wires)
    if act == 'bye':
        return bool(words & focus.WORDS['farewell'] or {'good','night'} <= words
                    or {'take','care'} <= words or {'see','you'} <= words)
    if act == 'greet':
        return bool(words & focus.WORDS['greeting'])
    return focus.eligible(wires, act)
