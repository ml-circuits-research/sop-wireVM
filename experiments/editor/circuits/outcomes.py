"""A migration check over effects independent of the wire names used to transport them."""
from collections import Counter
from hashlib import sha256
import json
import os
from multiprocessing import get_context
from shared import HERE, WORK, batches_of_sessions, episodes, initial_state, live_step, fingerprint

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
    for field in ('journal',):
        memory[field]=[dict(f,subject=world.path(f['subject'])) for f in memory[field]]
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


def digest_batch(episodes):
    count = Counter()
    hashes = {k:sha256() for k in SPLITS}
    for group in episodes:
        s = initial_state(group[0])
        for row in group:
            s, result = live_step(s,row)
            # The same portable VM has committed and read the graph back at this point.
            # Deliberately exclude derived model inputs, wire IDs and rendering bytes.
            state = old_identifiers(s)
            record = [row['session'],row['turn'],row['text'],row['calls'],result['response'],state]
            split = row['split']
            count[split] += 1
            hashes[split].update(json.dumps(record,sort_keys=True,separators=(',',':')).encode()+b'\n')
    return count, {k:hashes[k].digest() for k in count}


def main():
    digests = {k:sha256() for k in SPLITS}
    counts = Counter()
    with get_context('fork').Pool(int(os.getenv('WIREVM_SIM_WORKERS','8'))) as pool:
        stream = batches_of_sessions(episodes(SPLITS,audit_all_sources=True))
        for i,(n,keys) in enumerate(pool.imap(digest_batch,stream)):
            counts.update(n)
            for k,h in keys.items():
                digests[k].update(h)
            if i%300==0:
                print(i,dict(counts),flush=True)
    results = {k:dict(turns=counts[k],sha256=digests[k].hexdigest()) for k in SPLITS}
    report = dict(edition=fingerprint(),effects=results)
    print(report)
    original = HERE/'circuits/previous-effects.json'
    if original.is_file() and json.loads(original.read_text())['effects'] != results:
        raise ValueError('Changed outcome in the reference stream')
    (WORK/'migration-effects.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
