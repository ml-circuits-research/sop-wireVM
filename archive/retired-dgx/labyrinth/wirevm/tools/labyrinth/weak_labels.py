"""Offline only: propose missing boolean teaching labels from transcript + public schema.

No reference annotation is accepted by this API. Never call with a test-time reply.
"""
from collections import Counter
from math import log
from ..dialogue_space import pieces
from ..destinations import compatible, resolve
from ..effects import new_coordinates


def grams(reply):
    words=pieces(reply)
    return set(words) | {x+' '+y for x,y in zip(words,words[1:])}


class BooleanTeacher:
    def __init__(self,schemas):
        # Learn which public descriptor terms are too frequent to identify one field.
        self.schemas=schemas
        descriptors={(service,k):set(pieces(k.replace('_',' ')+' '+d))
                     for service,axes in schemas.items() for k,d in axes.items()}
        df=Counter(t for words in descriptors.values() for t in words)
        self.anchors={}
        for (service,k),words in descriptors.items():
            self.anchors[service,k]={w for w in words if len(w)>=3 and df[w]<=max(2,.06*len(descriptors))
                    and sum(w in descriptors[service,j] for j in schemas[service])==1}
        self.counts=[Counter(),Counter()]
        self.total=[0,0]

    def candidates(self,obs):
        service=obs['service']
        axes=self.schemas[service]
        shown=dict(obs['visible'])
        rows=compatible(obs['rows'],obs['visible'],axes)
        question=set(pieces(obs['utterance']))
        for k,v in resolve(rows,axes).items():
            if k in shown or v.casefold() not in ('true','false'):
                continue
            if question & self.anchors[service,k]:
                yield k,int(v.casefold()=='true')

    def observe(self,obs,reply):
        signs=[s for _,s in self.candidates(obs)]
        if len(signs)==1:
            s=signs[0]
            self.total[s]+=1
            self.counts[s].update(sorted(grams(reply)))

    def polarity(self,reply):
        """Directional words from pure training votes, shared across services."""
        assoc=[]
        for term in sorted(grams(reply)):
            f,t=[bag[term] for bag in self.counts]
            if f+t>=4:
                assoc.append(log((t+1)/(self.total[1]+2))-log((f+1)/(self.total[0]+2)))
        return sum(sorted(assoc,key=abs,reverse=True)[:3])

    def propose(self,obs,reply):
        base=set(new_coordinates(obs,self.schemas[obs['service']],reply))
        terms=set(pieces(reply))
        score=self.polarity(reply)
        candidates=dict(self.candidates(obs))
        repeated={k for k in candidates if self.anchors[obs['service'],k]&terms}
        aligned={k for k,s in candidates.items() if (2*s-1)*score>0.7}
        return {'base':base, 'question':base|set(candidates), 'echo':base|repeated,
                'polarity':base|aligned, 'echo_or_polarity':base|repeated|aligned}
