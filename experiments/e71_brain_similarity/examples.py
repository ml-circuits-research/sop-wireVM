"""Blind to direction. Fixed per-endpoint quota, then lowest remaining digests globally."""
from collections import defaultdict
import hashlib
from inputs import ROOT
from encode import clinc,panel
from paired import THRESHOLD
from audit71 import load
from consequences import read_index,tails


def main():
    choices = defaultdict(list)
    def record(test,key,prompt,expected,a,b):
        digest = hashlib.sha256((test+'|'+key).encode()).hexdigest()
        choices[test].append((digest,test,key,prompt,expected,a,b))

    sessions = {r['id']:r for r in panel()}
    memory = defaultdict(dict)
    for r in load('recall')[1]:
        if r['condition']=='full':
            memory[r['id']][r['owner']] = r
        elif r['condition']=='absent':
            assert (r['A_kind']=='session')==(r['B_kind']=='session')
    for sid,answers in memory.items():
        ok = [all(int(q[a+'_success']) for q in answers.values()) for a in 'AB']
        if ok[0]==ok[1]:
            continue
        meta = sessions[sid]
        text = ' '.join(meta[f's{j}'] for j in range(4))
        prompts = ' / '.join(meta[k+'_question'] for k in answers)
        target = ' / '.join(meta[k+'_value'] for k in answers)
        replies = [' / '.join(q[a+'_text'] for q in answers.values()) for a in 'AB']
        record('memory',sid,text+' '+prompts,target,*replies)
    prompts = {str(i):t for i,t,_,_ in clinc('test')}
    for r in load('actions')[1]:
        if (r['A']==r['label']) != (r['B']==r['label']):
            record('intent',r['index'],prompts[r['index']],r['label'],r['A'],r['B'])
    for r in load('traps')[1]:
        if r['kind']=='passive':
            continue
        a,b = [float(r[k]) for k in 'AB']
        def label(x):
            return ('same' if x>=THRESHOLD else 'different')+f' ({x:.3f})'
        if (a>=THRESHOLD)!=(b>=THRESHOLD):
            record('trap',r['index']+'-'+r['kind'],r['reference']+' / '+r['comparison'],
                   'different',label(a),label(b))
    inventory = read_index()
    for r in load('events')[1]:
        if r['A']!=r['B']:
            i = int(r['B_index'])
            neighbor = inventory[i]['text'] if i>=0 else 'no reading'
            hit = {'1':'in top five','0':'miss'}
            record('event',r['uid'],r['text'],r['target'],hit[r['A']],hit[r['B']]+' via '+neighbor)
    chosen = []
    extras = []
    for group in choices.values():
        ranked = sorted(group)
        chosen.extend(ranked[:4])
        extras.extend(ranked[4:])
    chosen.extend(sorted(extras)[:20-len(chosen)])
    assert len(chosen)==len({x[0] for x in chosen})==20
    lines = ['# E71 · Twenty A/B disagreements','',
             'The sample uses SHA-256 of test name, vertical bar and case ID. It takes up to four outcome disagreements per test, then fills by global digest order. The missing-source control had zero disagreements. This selection illustrates differences and cannot estimate their frequency.','',
             'A uses exact owner and field in memory, sparse E60 retrieval for intents, the original E54 table lookup for events and a word frequency cosine on E45. B uses the bound word star. Memory answers are independent branches. Each event shows one test tail and whether it is among five predicted tails.','',
             '| Test and ID | Input | Expected | A | B |','|---|---|---|---|---|']
    for _,test,key,*items in sorted(chosen,key=lambda x:(x[1],x[0])):
        values = [f'{test} {key}',*items]
        lines.append('| '+' | '.join(v.replace('|','&#124;').replace('\n',' ') for v in values)+' |')
    (ROOT/'examples.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
