"""Optional adapter to toolVSS ResultSession at fcdbc2e. No imports into the production path.

Model predictions remain frozen. A clarification is a host UI event, never a
verified assistant answer. Only ResultSession can commit an answer.
"""
from collections import defaultdict
import hashlib
import json
from ..destinations import compatible, resolve


def _snapshot(s):
    return hashlib.sha256(json.dumps([s.records,s.facts],sort_keys=True).encode()).hexdigest()


def diagnose(axes,rows,visible,goals,public):
    """Find a public partition that reduces the worst residual or distinguishes results."""
    if not goals or not set(goals)<=set(axes) or len(set(goals))!=len(goals):
        return dict(status='no-projection',resolved=(),residual=(),candidates=0)
    hits=compatible(rows,visible,axes)
    values=resolve(hits,goals)
    residual=tuple(k for k in goals if k not in values)
    info=dict(resolved=tuple(values), residual=residual, candidates=len(hits))
    if not hits:
        return dict(status='empty-snapshot',**info)
    if not residual:
        return dict(status='ready',**info)
    if not any(all(row.get(k) for k in goals) for row in hits):
        return dict(status='no-complete-row',**info)
    def variation(group):
        return len({tuple(row.get(k) for k in residual) for row in group})
    base=variation(hits)
    choices=[]
    for pivot in sorted(set(public)&set(axes)-set(goals)):
        groups=defaultdict(list)
        for row in hits:
            v=row.get(pivot)
            if not isinstance(v,str) or not v:
                break
            groups[v].append(row)
        else:
            if not 2<=len(groups)<=8:
                continue
            worst=max(variation(group) for group in groups.values())
            if worst>=base:
                continue
            missing=max(len(goals)-len(resolve(group,goals)) for group in groups.values())
            choices.append((missing,worst,len(groups),pivot,tuple(sorted(groups))))
    if not choices:
        return dict(status='no-public-split',**info)
    missing,worst,_,pivot,options=min(choices)
    return dict(status='clarify',field=pivot,options=options,worst_residual=missing,
                remaining_variants=worst,**info)


class ResidualSession:
    """One pending query, interactive retries. Call cancel() on host reset or task change."""
    def __init__(self,session,*,public=(),max_questions=2):
        self.s=session
        self.public=tuple(public)
        self.max_questions=max_questions
        self.cancel()

    def cancel(self):
        self.pending=None
        self.events=[]

    def _key(self):
        s=self.s
        return (id(s.index),s.bot.index,id(s.bot.history),s.source,_snapshot(s))

    def start(self,sop,*,goals=None):
        if self.pending is not None:
            raise ValueError('resolve or cancel previous question first')
        s=self.s
        if _snapshot(s)!=s.source:
            raise ValueError('attachment changed')
        self.events=[]
        if goals is None:
            goals=s.index.project(sop,s.facts,s.vocabulary,s.model) if sop else ()
        s.proposed=tuple(goals)
        return self._evaluate(sop,s.proposed,0)

    def _evaluate(self,sop,goals,count):
        s=self.s
        s.calls=[]
        d=diagnose(s.index.axes,s.records,s.facts,goals,self.public)
        self.events.append(dict(op='inspect',source=s.source,goals=goals,**d))
        if d['status']=='ready':
            # Full original set is rechecked, including previously unanimous fields.
            result,reason=s.execute(sop,goals,commit=True)
            self.events.append(dict(op='execute',reason=reason,calls=[str(w) for w in s.calls]))
            return result or dict(status='abstained',reason=reason,grounded=False)
        if d['status']=='clarify' and count<self.max_questions:
            self.pending=(self._key(),sop,goals,count,d)
            return dict(status='clarify',grounded=False,field=d['field'],options=d['options'])
        return dict(status='abstained',reason='budget' if d['status']=='clarify' else d['status'],
                    grounded=False)

    def choose(self,value):
        if self.pending is None:
            raise ValueError('no pending choice')
        saved,sop,goals,count,d=self.pending
        s=self.s
        if self._key()!=saved:
            self.pending=None
            return dict(status='abstained',grounded=False,reason='stale-snapshot')
        if value not in d['options']:
            return dict(status='abstained',grounded=False,reason='unknown-choice')
        self.pending=None
        self.events.append(dict(op='user-choice',field=d['field'],value=value))
        s.attach(s.records,[*s.facts,(d['field'],(value,))])
        return self._evaluate(sop,goals,count+1)
