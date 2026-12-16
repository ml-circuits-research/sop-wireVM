"""Hide SGD annotations at the boundary. Retain a replayable, closed read-only world."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path
import pickle

from prefixes import files, text
from wirevm.tools.dialogue_space import pieces
from wirevm.tools.offer_table import Table, digest

HERE = Path(__file__).resolve().parent
WORK = Path(os.environ['WORK'])
SPLITS = ('train','dev','test')


@dataclass(frozen=True)
class Episode:
    uid: str
    name: tuple
    required: tuple
    parameters: dict
    requested: tuple
    turns: tuple
    novel: bool
    group: str
    reference: tuple


    def visible(self, i):
        return {k:v for _,_,shown in self.turns[:i+1] for k,v in shown.items()}

    def reply(self, service, keys):
        """Release only a whole witnessed reply that answers this specific request."""
        if service!=self.name[0]:
            return None
        for question, msg, facts in self.turns[1:]:
            if set(question)==set(keys) and set(facts)==set(keys):
                return msg, facts
        return None


def extract(dialog,idx,frame,contracts,group,novel):
    call = frame['service_call']
    name = frame['service'],call['method']
    params = call['parameters']
    spec = contracts[name]
    if spec['is_transactional'] or not spec['required_slots'] or not frame['service_results']:
        return 'no read'
    if idx>9:
        return 'long'
    req = tuple(spec['required_slots'])
    defaults = spec['optional_slots']
    turns, labels, requested = [], {}, set()
    for j in range(0,idx,2):
        t = dialog['turns'][j]
        if len(t['frames'])!=1 or t['frames'][0]['service']!=name[0]:
            return 'mixed'
        acts=t['frames'][0]['actions']
        asked = ()
        if j:
            before = dialog['turns'][j-1]
            questions = [a for f in before['frames'] for a in f['actions']]
            if not questions or any(a['act']!='REQUEST' for a in questions):
                return 'other question'
            asked = tuple(sorted({a['slot'] for a in questions}))
        shown = {}
        for act in acts:
            k,values=act['slot'],act['canonical_values']
            if act['act']=='REQUEST':
                requested.add(k)
            elif act['act']=='INFORM' and k in params:
                if len(values)!=1 or values[0]!=params[k]:
                    return 'ambiguous'
                shown[k]=values[0]
            elif act['act'] not in ('INFORM_INTENT','INFORM'):
                return 'other act'
            elif act['act']=='INFORM' and k not in params:
                return 'unbound'
        if j and (not asked or set(asked)!=shown.keys()):
            return 'partial'
        labels.update(shown)
        turns.append((asked,text(t),shown))
    if not set(req)<=labels.keys() or not all(params[k]==defaults.get(k) for k in params.keys()-labels.keys()):
        return 'unstated'
    if any(v=='dontcare' for v in labels.values()):
        return 'open value'
    expected = tuple(digest((name,row)) for row in frame['service_results'])
    return Episode(dialog['dialogue_id'],name,req,params,tuple(sorted(requested)),tuple(turns),
                   novel,group,expected)


def record(split):
    file=WORK/(split+'.pkl')
    with file.open('rb') as f:
        return pickle.load(f)


def build():
    train_names=set()
    dev_names=set()
    training=set()
    for split in SPLITS:
        first=[]
        rows=defaultdict(list)
        for _,name,batch in files((split,)):
            if name=='schema.json':
                schema=batch
                continue
            for d in batch:
                if split=='train':
                    training.update(tuple(pieces(text(t))) for t in d['turns'][::2])
                found=False
                for i,t in enumerate(d['turns'][1::2]):
                    for f in t['frames']:
                        if f.get('service_call'):
                            s=f['service']
                            method=f['service_call']['method']
                            rows[s].append(((s,method),d['dialogue_id']+'@'+str(2*i+1),f['service_results']))
                            if not found:
                                first.append((d,2*i+1,f))
                                found=True
        contracts={(s['service_name'],m['name']):m for s in schema for m in s['intents']}
        tables={s['service_name']:Table(s,[r for r in rows[s['service_name']]
                 if not contracts[r[0]]['is_transactional']]) for s in schema}
        if split=='train':
            train_names=set(tables)
        if split=='dev':
            dev_names=set(tables)
        episodes=[]
        reasons=Counter()
        for d,i,f in first:
            s=f['service']
            group=('seen' if s in train_names else 'pilot' if s=='Flights_4' else
                   'development' if split=='test' and s in dev_names else 'new')
            novel=tuple(pieces(text(d['turns'][0]))) not in training
            e=extract(d,i,f,contracts,group,novel)
            if isinstance(e,str):
                reasons[e]+=1
                continue
            table=tables[s]
            read=table.read(e.name,e.parameters)
            valid=set(read.rows if read else ())
            if not valid.intersection(e.reference):
                reasons['unreproducible']+=1
                continue
            if any(not set(e.requested)<=table.rows[e.name][ref].keys() for ref in valid):
                reasons['unavailable reply']+=1
                continue
            if any(not (table.rows[e.name][ref].keys()-e.parameters.keys()) for ref in valid):
                reasons['no new information']+=1
                continue
            episodes.append(e)
        print(split,len(first),reasons,len(episodes),Counter(e.name[0] for e in episodes),
              'historical steps',sum(len(e.turns) for e in episodes),flush=True)
        assert len(first)==len(episodes)+sum(reasons.values())
        with (WORK/(split+'.pkl')).open('wb') as f:
            pickle.dump((schema,tables,episodes,reasons),f)


if __name__=='__main__':
    from episodes import build as materialize
    materialize()
