"""Place already read, complete messages in one user observation."""
from ..sop import serialize
from ..vm import VM


def observation(messages):
    """Retain each circuit's own references even if the reader reused its identifiers."""
    if not messages:
        raise ValueError('no message supplied')
    if len(messages)==1:
        return messages[0]
    joint = {}
    for i,(_,sop) in enumerate(messages):
        VM(ctxt=joint,name='part'+str(i)).remember(sop or '')
    return ' '.join(text for text,_ in messages),serialize(joint.values())
