"""Private evaluator. A supported request unlocks one original utterance, never a gold value."""
from collections import Counter
from wirevm.tools.discourse import surface
from wirevm.tools.destinations import terms


def replies(turns, syntax, end, gold):
    spans = {k:surface(v) for k,v in gold.items() if surface(v)}
    counts = Counter(spans.values())
    seen = set()
    result = {}
    for i,(text,_) in enumerate(turns[:end]):
        tokens = surface(text)
        matches = [(k,l,l+len(v)) for k,v in spans.items()
                   for l in range(len(tokens)-len(v)+1) if tokens[l:l+len(v)] == v]
        if i and i%2 == 0:
            available = Counter(terms(syntax[text])[0])
            for key,l,h in matches:
                if key in seen or counts[spans[key]] != 1:
                    continue
                if any(a<=l and h<=b and (a,b)!=(l,h) for _,a,b in matches):
                    continue
                if Counter(spans[key])<=available:
                    result[key] = i
        seen.update(k for k,_,_ in matches)
    return result


class Arena:
    def __init__(self, turns, syntax, social=False):
        self.end = 1 if social else next(i for i,(_,o) in enumerate(turns) if o)
        self.goal = None if social else turns[self.end][1][:2]
        self.index = {} if social else replies(turns,syntax,self.end,self.goal[1])
        self.messages = {i:(turns[i][0],syntax[turns[i][0]]) for i in range(0,self.end,2)}

    def respond(self, action, spent):
        if self.goal is None or not action or not action.role or action.method != self.goal[0]:
            return None
        step = self.index.get(action.role)
        return None if step in spent else step

    def correct(self, action):
        return bool(action and not action.role and (action.method,action.arguments) == self.goal)
