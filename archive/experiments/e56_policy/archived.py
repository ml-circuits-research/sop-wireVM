"""Menu order in the published E56 training traces, isolated from later runtime versions."""
from wirevm.tools import chat,utterance
from experiments.e53_chat import legacy


def archived_event(sentence):
    """Preserve E56 menu IDs. The original timing check distinguished markers from modifiers."""
    root=legacy.event(sentence)
    if not root:
        return
    clause=next(w for w in sentence if w.id==root['clause'])
    tense=utterance.tense(clause)
    gaps=set(root['gaps'])-{'next'}
    if tense=='past' and 'how' in gaps:
        gaps.add('next')
    if tense=='unknown':
        gaps.intersection_update({'why'})
    if any(v.casefold() in utterance.C['time_marker'] for w in sentence for v in w.all('marker')):
        gaps.discard('when')
    return dict(root,tense=tense,gaps=sorted(gaps))


class ReplayVM(chat.ChatVM):
    event=staticmethod(archived_event)
