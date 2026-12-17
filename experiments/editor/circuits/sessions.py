"""Length and state integrity on the existing test split. Use supplied programs only."""
from collections import Counter
import json
from shared import (WORK, Session, episodes, fingerprint, context, initial_state, live_step,
                    parse, single, specification)
from wirevm.tools.editor_policy import demonstration
from gemma_data import example


def audit():
    histogram=Counter()
    turns=Counter()
    peaks=Counter()
    sample=None
    for group in episodes(('test',)):
        ops=[tuple(w.type for w in parse(r['calls'])) for r in group]
        n=len(group)
        kind='dialogue' if all(k.startswith('tool.dialog-') for row in ops for k in row) else (
            'drawing' if all(k.startswith('tool.draw-') for row in ops for k in row) else 'mixed')
        histogram[kind,n]+=1
        if kind=='drawing' or not 5<=n<=20:continue
        s=initial_state(group[0])
        transcript=[]
        for r,actions in zip(group,ops):
            after,row=live_step(s,r)
            full=after.dump()
            restored=Session.load(full)
            if (restored.dump()!=full or restored!=after or
                    restored.prompt('')!=after.prompt('') or
                    single(context(restored))!=single(context(after))):
                raise ValueError('Session changed on reload')
            if all(k.startswith('tool.dialog-') for k in actions):
                if s.scene!=after.scene or s.focus!=after.focus or s.pending!=after.pending:
                    raise ValueError('Dialogue crossed into the drawing state')
                turns['dialogue_checks']+=1
            elif all(k.startswith('tool.draw-') for k in actions):
                if s.world!=after.world:
                    raise ValueError('Drawing crossed into dialogue memory')
                turns['drawing_checks']+=1
            turns['reloads']+=1
            rep,_=demonstration(*(parse(row[k]) for k in ('state','input','trace')))
            _,prefix,tokens=example(s,row)
            peaks['wire_positions']=max(peaks['wire_positions'],len(rep.types))
            peaks['input_tokens']=max(peaks['input_tokens'],prefix)
            peaks['output_tokens']=max(peaks['output_tokens'],len(tokens)-prefix)
            peaks['active_wires']=max(peaks['active_wires'],len(tuple(context(s))))
            peaks['saved_wires']=max(peaks['saved_wires'],len(full.splitlines()))
            transcript.append(dict(request=r['text'],response=row['response'],operations=actions))
            s=restored
        if kind=='mixed' and (sample is None or n>len(sample['turns'])):
            sample=dict(session=group[0]['session'],turns=transcript)
    if sum(histogram.values())!=specification()['counts']['test.sessions']:
        raise ValueError('Missing test sessions')
    counts={k:{n:histogram[k,n] for kind,n in sorted(histogram) if kind==k}
            for k in ('drawing','dialogue','mixed')}
    result=dict(dataset=fingerprint(),by_requests=counts,checked='dialogue and mixed sessions with 5 to 20 requests',
                checks=turns,peaks=peaks,longest_mixed=sample)
    print(counts,turns,peaks)
    (WORK/'sessions.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')


if __name__=='__main__':
    audit()
