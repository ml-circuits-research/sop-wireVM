"""Optional toolVSS scorer for an identity request and its independently sourced evidence.

The scorer may change which observed field is consulted. Values and provenance always
come from the original user clause. No state from training is written into a session.
"""
import math
import numpy as np
from . import session


def request_candidate(wires,turn):
    mentions = [(w,p) for w in wires if (p:=session.possessive(w,turn))]
    qs = [w for w in wires if w.get('form')=='interrogative']
    if len(mentions)!=1 or len(qs)!=1 or any(w.all('negation') for w in wires):
        return
    mention,query = mentions[0]
    # Exclude the candidate itself (including owner, name and qualifiers) from the
    # intent features. Neither familiar names nor the field inventory can solve this.
    feats = {'bias':1}
    for w in wires:
        if w.id==mention.id:
            continue
        tag = w.get('form',w.type)
        feats['node:'+tag] = 1
        for role,value in w.strings():
            x = value.casefold()
            feats[role+'='+x] = 1
            feats[tag+'/'+role+'='+x] = 1
            if role=='verb':
                if x in session.FORMS['inquiry']:
                    feats[tag+'/inquiry'] = 1
                if x in session.FORMS['copula']|session.FORMS['past']:
                    feats[tag+'/copula'] = 1
        for role,target in w.refs():
            if target==mention.id:
                feats[tag+'/mention:'+role] = 1
    return query,feats


def projected_claim(wires,turn):
    """Admit the original checked claims plus the symmetric reading of a name equation."""
    original = session.claim(wires,turn)
    if original is not None:
        return dict(original,direction='subject')
    if turn.get('speaker')!='user':
        return
    clauses = [w for w in wires if w.type=='syntax.clause']
    if len(clauses)!=1 or any(w.type not in ('syntax.nominal','syntax.clause') for w in wires):
        return
    c = clauses[0]
    words = session.atoms(wires)
    if (c.get('form')!='declarative' or c.get('verb','').casefold() not in session.FORMS['copula']
            or words & session.FORMS['uncertain'] or c.all('auxiliary')):
        return
    if any(x.casefold() not in session.FORMS['discourse']|session.FORMS['correction']
           for x in c.all('modifier')):
        return
    if len(c.all('subject'))!=1 or len(c.all('complement'))!=1:
        return
    index = {w.id:w for w in wires}
    subject = index.get(c.get('subject'))
    prop = index.get(c.get('complement'))
    if not subject or subject.type!='syntax.nominal' or not prop or len(wires)!=3:
        return
    assignment = session.possessive(prop,turn)
    value = subject.get('head','')
    if (not assignment or subject.all('dependent') or not value or not value[0].isupper()
            or value.casefold() in session.FORMS['pronoun']):
        return
    return dict(owner=assignment[0],field=assignment[1],value=value,turn=turn.id,clause=c.id,
                positive=not (c.all('negation') or words & session.KB['negation']),
                corrected=bool(words & session.FORMS['correction']),direction='complement')


def score(weights,features):
    return math.fsum(weights.get(k,0.)*v for k,v in features.items())


class Support:
    """A shared-sense indicator and SODA neighborhood scores are evidence, never values."""
    def __init__(self,model):
        self.index = {str(word):i for i,word in enumerate(model['source_words'])}
        self.vectors = model['source_points'].astype(np.float32)
        self.senses = [set(str(s).split()) for s in model['source_senses']]
        self.weights = {}
        self.minimum = {}
        for task in ('request','match'):
            self.weights[task] = dict(zip(model['source_'+task+'_keys'].tolist(),
                                         model['source_'+task+'_weights'].tolist(),strict=True))
            self.minimum[task] = float(model['source_'+task+'_cut'][0])

    def features(self,query,claim):
        owner,field = query
        a,b = field,claim['field']
        feats = {'bias':1,'owner':int(owner==claim['owner']),'exact':int(a==b),
                 'inverted':int(claim['direction']=='complement')}
        if a!=b and a in self.index and b in self.index:
            x,y = self.index[a],self.index[b]
            left,right = self.senses[x],self.senses[y]
            feats['shared'] = int(bool(left & right))
            feats['context'] = float(self.vectors[x] @ self.vectors[y])
        return feats

    def query(self,wires,turn):
        candidate = request_candidate(wires,turn)
        if candidate is None:
            return
        query,feats = candidate
        raw = score(self.weights['request'],feats)
        if raw>=self.minimum['request']:
            return query

    def consult(self,wires,turn,timeline):
        query = self.query(wires,turn)
        return self.find(query,timeline) if query else None

    def find(self,query,timeline):
        # Rank fields, never records by freshness alone. Keep all revisions of the
        # selected field for chronological denial and conflict resolution.
        fields = {}
        rows = []
        for header,sentences in timeline:
            current = []
            for sentence in sentences:
                claim = projected_claim(sentence,header)
                if not claim or query[0]!=claim['owner']:
                    continue
                feats = self.features(query,claim)
                raw = score(self.weights['match'],feats)
                field = claim['field']
                fields[field] = max(fields.get(field,-math.inf),raw)
                current.append(claim)
            rows.append(current)
        accepted = [f for f,s in fields.items() if s>=self.minimum['match']]
        info = dict(requested=query[1],candidates=fields)
        if not accepted:
            return dict(owner=query[0],field=query[1],status='absent',**info)
        # A polysemous label cannot silently merge distinct people. An exact
        # reference disambiguates, otherwise ask for more information.
        if len(accepted)>1 and query[1] not in accepted:
            return dict(owner=query[0],field=query[1],status='conflict',**info)
        chosen = query[1] if query[1] in accepted else accepted[0]
        result = session.resolve((query[0],chosen),rows)
        return dict(result,**info)


def projection(wires,turn):
    """Return the governing nominal(s) of a request like the address of my friend."""
    candidate = request_candidate(wires,turn)
    if candidate is None:
        return ()
    index = {w.id:w for w in wires}
    ref = next(w.id for w in wires if session.possessive(w,turn))
    return tuple((link.get('marker','').casefold(),parent.get('head','').casefold())
                 for link in wires if link.type=='syntax.relation' and link.get('to')==ref
                 and (parent:=index.get(link.get('from'))) and parent.type=='syntax.nominal')


class GroundedSupport(Support):
    """An optional certificate for the attribute and the field being consulted."""
    def __init__(self,model):
        super().__init__(model)
        self.projects = {tuple(link) for link in model['source_projection'].tolist()}

    def features(self,query,claim):
        owner,field = query
        source = claim['field']
        a,b = self.index.get(field),self.index.get(source)
        shared = a is not None and b is not None and bool(self.senses[a]&self.senses[b])
        return dict(bias=1,owner=int(owner==claim['owner']),exact=int(field==source),
                    shared=int(field!=source and shared))

    def query(self,wires,turn):
        if any(key not in self.projects for key in projection(wires,turn)):
            return None
        return super().query(wires,turn)

    def consult(self,wires,turn,timeline):
        links = projection(wires,turn)
        if any(key not in self.projects for key in links):
            owner,field = request_candidate(wires,turn)[0]
            return dict(owner=owner,field=field,status='unsupported',projection=links,unresolved=True)
        query = super().query(wires,turn)
        if query is None:
            return None
        answer = self.find(query,timeline)
        if links:
            answer['projection'] = links
        if answer['status']!='found' and (links or answer.get('candidates')):
            answer['unresolved'] = True
        return answer

    def find(self,query,timeline):
        # A participant and a lexical witness are required in addition to the calibrated score.
        result = super().find(query,timeline)
        if result['status']=='found':
            proof = self.features(query,result)
            if not (proof['owner'] and (proof['exact'] or proof['shared'])):
                return dict(owner=query[0],field=query[1],status='unsupported',requested=query[1])
            result['basis'] = 'literal' if proof['exact'] else 'shared-sense'
            if proof['shared']:
                a,b = self.index[query[1]],self.index[result['field']]
                result['senses'] = sorted(self.senses[a]&self.senses[b])
        return result
