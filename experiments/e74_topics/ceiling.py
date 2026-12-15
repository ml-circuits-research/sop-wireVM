"""Post-hoc capacity audit with the policy frozen. No answer is sent back into a dialogue."""
from collections import Counter,defaultdict
import csv,json
import numpy as np
from bootstrap import published
from replay_topics import cases,HERE,agents,tool,parse
from wirevm.tools import context_tone


def main():
    b = agents()[1]
    policy = b.policy
    families = dict(policy['tone_families'])
    s = json.loads((HERE/'replay.json').read_text())
    rows = published(s['domain'],s['sha'])
    trace,targets = [],[]
    for item,r in zip(cases(),rows,strict=True):
        split,uid,j,text,graphs = item
        if not all(graphs):
            trace.append([split,uid,j,'unread','','','',''])
            continue
        parts = [parse(g) for g in graphs]
        act = r['parent_act']
        tone = families.get(act)
        signal = context_tone.predict(context_tone.observations(parts),policy['context_map'])
        all_anchors = [k for k,ws in enumerate(parts) if tool.anchor(ws)]
        eligible = None
        if not all_anchors:
            stage = 'no eligible source'
        elif any(w.get('form') in ('interrogative','imperative') for part in parts for w in part) or any(
                context_tone.contrast(part) for part in parts):
            stage = 'mixed turn, request or contrast'
        elif not tone and (act not in ('ack','understand') or len(parts)<2):
            stage = 'other act or single neutral'
        elif tone and (not signal or tone!=signal['sign'] or signal['sentence'] not in all_anchors):
            stage = 'no compatible source cue'
        elif not tone and signal:
            stage = 'other cue'
        else:
            stage = 'before model'
            family = tone or 'neutral'
            idx = list(policy['binding_signs']).index(family)
            prefix = next(str(t) for f,t in policy['binding_intros'] if f==family)
            scores = []
            for k in all_anchors:
                if tone and signal['sentence']!=k:
                    continue
                p = tool.probabilities(policy['binding_weights'],parts[k],k,len(parts))[1:]
                scores.append((float(p[idx]),k,idx==int(p.argmax())))
            strongest,k,wins = max(scores)
            wording = tool.wording(parts[k],prefix,b.surfaces)
            if wording:
                targets.append(wording)
            eligible = (parts[k],wording,wins,strongest>=policy['binding_limits'][idx])
        trace.append([split,uid,j,stage,int(bool(all_anchors)),r['candidate_status'],r['parent_reply'],eligible])
    b.reader.read(sorted(set(targets)),jobs=10,chunk=64)
    out = defaultdict(Counter)
    rows = []
    for split,uid,j,stage,possible,status,prior,data in trace:
        c = out[split]
        c[stage]+=1
        c['n']+=1
        c['source']+=int(possible or 0)
        if not data:
            continue
        segment,text,wins,above = data
        surface = text and b.surfaces.get(text)
        ok = bool(surface and tool.verified(segment,tool.anchor(segment),surface['sop']))
        c['verifiable']+=int(ok)
        c['same_family']+=int(wins)
        c['same_family_and_above']+=int(wins and above)
        c['actually_sent']+=int(status=='verified')
        rows.append([split,uid,j,prior,text,int(ok),int(wins),int(above),status])
    with (HERE/'diagnostic.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('split uid turn parent hypothetical verified same_family above actual_status'.split())
        w.writerows(rows)
    (HERE/'room.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out)


if __name__=='__main__':
    main()
