"""State-conditioned forecasting, operator choice and local SOP execution."""
from __future__ import annotations
from collections import defaultdict
from math import log
import numpy as np

from ... import Wire, parse
from ...sop import ATOM, REF
from .bundle import load_model
from .state import features, fingerprint, digest, norm
from .mining import bind, licensed, HOLE, sketch, prefixes


def probabilities(counter):
    n = sum(counter.values())
    return {k:v/n for k,v in sorted(counter.items())}


def mix(prior, table, keys, pre=''):
    """Shrink local estimates toward the prior. Cap the total influence of word cues."""
    out = dict(prior)
    total = 1.
    num_cues = sum(k.startswith('cue/') for k in keys)
    for k in keys:
        c = table.get(pre+k)
        if not c:
            continue
        n = sum(c.values())
        group = k.split('/',1)[0]
        mass = dict(move=2., pair=2., predicate=3., history=1.5, cue=6./max(1,num_cues))[group]
        weight = mass*n/(n+32.)
        total += weight
        for name, count in c.items():
            out[name] = out.get(name,0.) + weight*count/n
    return {name:p/total for name,p in out.items()}


def program(index, has_slot):
    """A small acyclic language. An operation's id is also its result address."""
    def call(i,name,**args):
        return str(Wire(f'p{i}','tool.'+name,[(k, REF if v.startswith('p') else ATOM, v)
                                                     for k,v in args.items()]))
    calls = [call(0,'lab.select',op=str(index))]
    if has_slot:
        calls += [call(1,'lab.recall',op='p0'),call(2,'lab.bind',source='p1',op='p0')]
    i = len(calls)
    calls.append(call(i,'lab.verify',frame='p'+str(i-1)))
    calls.append(call(i+1,'lab.render',verified='p'+str(i)))
    calls.append(call(i+2,'halt',answer='p'+str(i+1)))
    return calls


def execute(history, operators, calls):
    """Replay on a private register file. No input literal can become executable code."""
    if not history or not history[-1].readable or len(calls) not in (4,6):
        raise ValueError('missing input or incomplete plan')
    first = parse(calls[0])
    if len(first)!=1 or first[0].type!='tool.lab.select':
        raise ValueError('missing selector')
    idx = int(first[0].get('op','-1'))
    if not 0<=idx<len(operators):
        raise ValueError('unknown operator')
    op = operators[idx]
    if list(calls) != program(idx, bool(op['slot'])):
        raise ValueError('invalid graph or reference')
    regs = {}
    for line in calls:
        wire, = parse(line)
        args = {k:regs[v] for k,v in wire.refs()}
        name = wire.type
        if name == 'tool.lab.select':
            result = (op, None)
        elif name == 'tool.lab.recall':
            result = bind(history,args['op'][0]['slot'])
        elif name == 'tool.lab.bind':
            result = (args['op'][0],args['source'])
        elif name == 'tool.lab.verify':
            rule, evidence = args['frame']
            if not licensed(rule['parts'],bool(evidence)) or evidence != bind(history,rule['slot']):
                raise ValueError('unlicensed surface or ungrounded slot')
            result = (rule['parts'], evidence)
        elif name == 'tool.lab.render':
            parts, evidence = args['verified']
            value = evidence['value'] if evidence else ''
            result = ([part.replace(HOLE,value) for part in parts],[evidence] if evidence else [])
        elif name == 'tool.halt':
            return args['answer']
        else:
            raise ValueError('unknown instruction')
        regs[wire.id] = result
    raise ValueError('missing halt')


class Policy:
    def __init__(self, model):
        self.model = model
        self.use_vsa = self.use_effects = True
        self.prior_actions = probabilities(model['actions'])
        self.prior_effects = probabilities(model['effects'])
        self.by_action = {k:probabilities(v) for k,v in model['by_action'].items()}
        self._seen = set(model['seen'])
        self._ids = set(model['ids'])
        self._groups = set(model['groups'])
        self.ops = model['operators']
        self.prototypes = np.array([r['vector'] for r in self.ops],dtype='f')/1024
        self.ctx = defaultdict(list)
        self.support = np.array([r['count'] for r in self.ops],float)
        self.base = np.log(self.support+1)
        for i,r in enumerate(self.ops):
            for k,v in r['contexts'].items():
                self.ctx[k].append((i,v))
        # Log frequency ratios contrast a cue's prevalence under one rule against the bank.
        for k, pairs in self.ctx.items():
            ids, val = np.array(pairs).T
            freq = val.sum()/self.support.sum()
            contrast = np.log((val+6*freq)/(self.support[ids]+6)/freq)
            self.ctx[k] = (ids, np.clip(contrast,-2.,4.))
        self.programs = [program(i,bool(r['slot'])) for i,r in enumerate(self.ops)]

    @classmethod
    def load(cls, path):
        return cls(load_model(path))

    def seen(self, text):
        return digest(text) in self._seen

    def check_split(self, uid, turns):
        if uid in self._ids or fingerprint(turns) in self._groups:
            raise ValueError('training dialogue in evaluation split')

    def actions(self,h):
        return mix(self.prior_actions,self.model['conditional'],features(h))

    def effects(self,h,recorded_action):
        return mix(self.by_action.get(recorded_action,self.prior_effects),
                   self.model['observed'],features(h),recorded_action+'|')

    def routes_to(self,literal):
        """Map a previously observed future cue to question operators, without asserting the cue."""
        literal = norm(literal)
        out = {}
        for i, op in enumerate(self.ops):
            for family in prefixes(op['parts'][-1].split(HOLE)[0].rstrip(' ?')+'?'):
                for obs in self.model['families'].get(family,()):
                    if (obs['literal']==literal and op['parts'][-1].endswith('?')
                            and (i not in out or out[i]['n']<obs['n'])):
                        out[i] = dict(obs,family=family)
        return out

    def plan(self,history,limit=72,sentences=4,*,target_effect=None,target_literal=None):
        def stop(why):
            return dict(status='abstained',calls=[],sentences=[],evidence=[],
                        explanation=dict(reason=why,reachable_actions=[],reachable_texts=[]))
        if not history or not history[-1].readable or limit<4 or sentences<1:
            return stop('unreadable or insufficient budget')
        if target_effect is not None and target_effect not in self.prior_effects:
            raise ValueError('unknown observation class')
        if target_literal is not None and target_effect is not None:
            raise ValueError('specify a single pilot destination')
        routes = self.routes_to(target_literal) if target_literal is not None else None
        if routes is not None and not routes:
            return stop('no induced route to this observation')
        keys = features(history)
        moves = self.actions(history)
        target = (mix(self.prior_effects,self.model['marginal'],keys) if target_effect is None
                  else {target_effect:1.})
        # Similarity proposes a route. The slot address must still resolve exactly.
        scores = .31*self.base
        if self.use_vsa:
            scores += 4.*np.einsum('ij,j->i',self.prototypes,sketch(history))
        licensed_ids = set()
        for key in keys:
            if key not in self.ctx:
                continue
            ids, lift = self.ctx[key]
            group = key.split('/',1)[0]
            scores[ids] += lift*dict(move=.30,pair=.30,predicate=.65,history=.20,cue=.42)[group]
            if group in ('predicate','cue','pair','history'):
                licensed_ids.update(ids.tolist())
        predicted = {}
        feasible, texts, possible = [], set(), set()
        previous = {norm(t.text) for t in history[-6:] if t.role!=history[-1].role}
        if routes is not None:
            licensed_ids.intersection_update(routes)
        for i in sorted(licensed_ids):
            op = self.ops[i]
            if len(op['parts']) > sentences or len(self.programs[i]) > limit:
                continue
            if op['slot']:
                try:
                    value = bind(history,op['slot'])['value']
                except ValueError:
                    continue
            else:
                value = ''
            text = ' '.join(op['parts']).replace(HOLE,value)
            if norm(text) in previous:
                continue
            a = op['action']
            if a not in predicted:
                predicted[a] = mix(self.by_action.get(a,self.prior_effects),
                                    self.model['observed'],keys,a+'|')
            # Shrink sparse operator outcomes to the history+move estimate.
            n = sum(op['outcomes'].values())
            pr = {k:(op['outcomes'].get(k,0)+16*p)/(n+16) for k,p in predicted[a].items()}
            agreement = sum(min(p,pr.get(k,0)) for k,p in target.items())
            score = float(scores[i])+.55*log(moves.get(a,0)+.01)+(.55 if value else 0.)
            if self.use_effects:
                score += (2. if target_effect is None else 8.)*agreement
            if routes is not None:
                # A directional empirical score; no inferred causal success.
                score += log(routes[i]['hits']/(routes[i]['n']+20))
            feasible.append((score,i,pr))
            possible.add(a)
            texts.add(text)
        if not feasible:
            return stop('no permitted operator with contextual support')
        feasible.sort(key=lambda x:(-x[0],x[1]))
        score, chosen, distribution = feasible[0]
        op = self.ops[chosen]
        calls = self.programs[chosen][:]
        parts, evidence = execute(history,self.ops,calls)
        details = dict(operator=chosen, action=op['action'], support=op['support'],
                       action_forecast=moves, next_observation=distribution, target=target,
                       explicit_target=target_effect, binding=evidence,
                       lexical_probe=routes[chosen] if routes is not None else None,
                       demonstrations=op['sources'], admissible_programs=len(feasible),
                       reachable_actions=sorted(possible),reachable_texts=sorted(texts),
                       alternatives=[dict(op=i,score=round(s,5),action=self.ops[i]['action'])
                                     for s,i,_ in feasible[:4]])
        return dict(status='complete',sentences=parts,calls=calls,evidence=evidence,explanation=details)
