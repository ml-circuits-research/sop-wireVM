"""Resolve a reply to a visible list. Classifiers can reject a mention, never supply a value."""
import csv
import re
from .. import parse
from . import dialogue,feeling,open_move,source_match

TOKEN = re.compile(r"[^\W_]+")
with (dialogue.ROOT/'worlds/dialogue/references.csv').open() as table:
    WORDS = {r['role']:set(r['values'].split()) for r in csv.DictReader(table)}
ORDER = ('first','second','third','fourth','fifth')


def tokens(text):
    return TOKEN.findall(text.casefold())


def contains(words,phrase):
    return bool(phrase) and any(words[i:i+len(phrase)]==phrase for i in range(len(words)-len(phrase)+1))


def candidates(circuits,names,previous,network=None):
    """Return the same evidence at fit and inference. Ignore service, slot and record ids."""
    if not circuits or not all(circuits):
        return []
    graph = [w for sop in circuits for w in parse(sop)]
    values = [s.casefold() for w in graph for _,s in w.strings()]
    words = [tok for s in values for tok in tokens(s)]
    cues = set(values)
    negative = bool(cues & (feeling.SCOPE['negation']|WORDS['cancel']) or any(w.all('negation') for w in graph))
    common = {'bias':1,'negative':int(negative),'multi':int(len(circuits)>1)}
    if network is not None:
        act = open_move.predict(network,circuits,previous)
        common['predicted/'+act] = 1
    for w in graph:
        common['node/'+w.get('form',w.type)] = 1
        if w.get('verb'):
            common['verb/'+w.get('verb').casefold()] = 1
        for key,_ in w.refs():
            common['role/'+key] = 1
    support = []
    for i,name in enumerate(names):
        label = tokens(name)
        named = contains(words,label)
        pos = set(WORDS[ORDER[i]]) if i<len(ORDER) else set()
        if i==len(names)-1:
            pos.update(WORDS['last'])
        ordinal = bool(cues & pos)
        if cues & WORDS['position'] and str(i+1) in cues:
            ordinal = True
            pos.add(str(i+1))
        bare = bool(ordinal and cues<=pos|WORDS['choice']|WORDS['position']|WORDS['frame'])
        head = any(w.type=='syntax.nominal' and w.get('head','').casefold() in WORDS['choice']
                   and set(t.casefold() for t in w.all('dependent')) & pos for w in graph)
        # A single literal statement of the whole name is also clean evidence.
        exact = bool(named and words==label)
        feats = dict(common,named=int(named),ordinal=int(ordinal),bare=int(bare),head=int(head),
                     exact=int(exact),overlap=len(set(label)&set(words))/max(1,len(set(label))))
        # In "my first job" the ordinal modifies the job. A classification
        # score cannot convert that into a reference to a displayed entity.
        referent = head or bare or any(w.get('head','').casefold() in pos for w in graph)
        support.append((feats,exact or bare,named or ordinal, named or (ordinal and referent)))
    unique = sum(int(s[2]) for s in support)==1
    return [(f,literal,bool(unique and match and not negative)) for f,literal,_,match in support]


class Resolver:
    def __init__(self,policy):
        self.net = {k.removeprefix('issue_net_'):v for k,v in policy.items() if k.startswith('issue_net_')} or None
        self.weights = dict(zip(policy['issue_features'],policy['issue_weights'],strict=True))
        self.cut = float(policy['issue_cut'])
        self.literal = bool(policy['issue_literal'])

    def select(self,circuits,names,previous):
        if len(names)<2:
            return None
        for i,(features,literal,licensed) in enumerate(candidates(circuits,names,previous,self.net)):
            if not licensed:
                continue
            score = float(source_match.score(self.weights,features))
            accept = literal if self.literal else score>=self.cut
            if accept:
                return dict(position=i,score=score,matched='name' if features['named'] else 'position',
                            act=next((k.split('/',1)[1] for k in features if k.startswith('predicted/')),None))
        return None
