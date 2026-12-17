"""A migration check over effects independent of the wire names used to transport them."""
from collections import Counter
from hashlib import sha256
import json
import os
from multiprocessing import get_context
from shared import parse,HERE, WORK, batches_of_sessions, episodes, initial_state, live_step, fingerprint

SPLITS = ('train','dev','test')


def old_identifiers(s):
    # Only this differential check can translate an opaque ID to an old path.
    # Fail on collisions. The frozen legacy stream did not support two peers.
    state={k:s._data[k] for k in ('scene','pending','focus','names','world','last','index')}
    memory=dict(state['world'])
    state['world']=memory
    entities=memory.pop('entities')
    if not entities:return state
    world=s.world
    if len(set(world.paths.values()))!=len(entities):
        raise ValueError('Legacy identity comparison is ambiguous')
    memory['journal']=[dict(f,subject=world.path(f['subject'])) for f in memory['journal']]
    memory['topic']=world.path(memory['topic'])
    memory['mentions']=[[world.path(k),*v] for k,*v in memory['mentions']]
    state['names']=[[world.path(k),*v] for k,*v in state['names']]
    if memory['waiting']:
        k,*v=memory['waiting']
        memory['waiting']=[world.path(k),*v]
    if memory['clarification']:
        field,keys=memory['clarification']
        memory['clarification']=[field,list(map(world.path,keys))]
    return state


def changed_clarification(s,result,prior):
    # The old find tool dropped the candidates when names collided. Compare
    # that one difference only after independently identifying the full set.
    pending=s.world.clarification
    if not pending or prior or 'tool.dialog-find ' not in result['calls']:return False
    rows=parse(result['trace'])
    item,=(w for w in rows if w.type=='dialog.finding')
    if item.get('subject')!='*' or item.get('status')!='ambiguous' or item.get('field')!=pending[0]:
        raise ValueError('Unexpected clarification')
    source,=(w.get('mention') for w in rows if w.type=='tool.dialog-find')
    name,=(w.get('text') for w in parse(result['input']) if w.id==source and w.type=='vm.value')
    choices=[k for (k,f),claim in s.world.current().items()
             if f=='name' and claim.positive and claim.value.casefold()==name.casefold()]
    if len(choices)<2 or tuple(choices)!=pending[1]:
        raise ValueError('Unjustified or incomplete candidate list')
    return True


def digest_batch(episodes):
    count = Counter()
    hashes = {k:sha256() for k in SPLITS}
    current={k:sha256() for k in SPLITS}
    changes=Counter()
    for group in episodes:
        s = initial_state(group[0])
        previous_choices=None
        for row in group:
            prior=s._data['world']['clarification']
            s, result = live_step(s,row)
            # The same portable VM has committed and read the graph back at this point.
            # Deliberately exclude derived model inputs, wire IDs and rendering bytes.
            state = old_identifiers(s)
            record = [row['session'],row['turn'],row['text'],row['calls'],result['response'],state]
            split = row['split']
            count[split] += 1
            body=json.dumps(record,sort_keys=True,separators=(',',':')).encode()+b'\n'
            current[split].update(body)
            if state['world']['clarification'] and changed_clarification(s,result,prior):
                changes[split]+=1
                previous_choices=s.world.clarification
            elif previous_choices and s.world.clarification==previous_choices:
                changes[split+'.carried']+=1
            else:previous_choices=None
            if previous_choices:
                # Reconstruct the previous observable for comparison only.
                state['world']['clarification']=[]
                body=json.dumps(record,sort_keys=True,separators=(',',':')).encode()+b'\n'
            hashes[split].update(body)
    return count, {k:(hashes[k].digest(),current[k].digest()) for k in count},changes


def main():
    digests = {k:sha256() for k in SPLITS}
    observed={k:sha256() for k in SPLITS}
    changes=Counter()
    counts = Counter()
    from shared import fingerprint,specification
    specification()
    from circuits.edition import groups,metadata
    source=metadata()
    with get_context('fork').Pool(int(os.getenv('WIREVM_SIM_WORKERS','8'))) as pool:
        stream = batches_of_sessions(groups(SPLITS))
        for i,(n,keys,delta) in enumerate(pool.imap(digest_batch,stream)):
            counts.update(n)
            changes.update(delta)
            for k,(h,actual) in keys.items():
                observed[k].update(actual)
                digests[k].update(h)
            if i%300==0:
                print(i,dict(counts),flush=True)
    results = {k:dict(turns=counts[k],sha256=digests[k].hexdigest()) for k in SPLITS}
    report = dict(dataset=fingerprint(),source=source,validator=sha256(open(__file__,'rb').read()).hexdigest(),effects=results,
        comparison='effects reconstructs the prior empty choice list only on a proven same-name ambiguity',
        observed={k:dict(turns=counts[k],sha256=observed[k].hexdigest()) for k in SPLITS},
        pending_choices_after_same_name=dict(changes))
    print(report,flush=True)
    original = HERE/'circuits/previous-effects.json'
    if json.loads(original.read_text())['effects'] != results:
        raise ValueError('Changed outcome in the reference stream')
    (WORK/'migration-effects.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
