"""Join a turn-level qualitative review to replayed public worlds and window sizes."""
import json,subprocess
from pathlib import Path
from metrics import save
from positions import data,Edition,measure

# One reading of each committed request against its own starting state.
# P = plausible coverage of requested effects, M = missing or wrong,
# U = uncertain. This is an audit, never an automatic change of targets.
notes={
 8:{
  0:('U','Stores sister and name. The broader reason for remembering her is missing.'),
  1:('P','Relabels selected edge and adds both labelled connections.'),
  2:('M','No placement to the right for Platform Guard.'),
  3:('M','Stores the early shift as an occupation.'),
  4:('P','Adds the two nodes with relative positions and both labelled connections.'),
  6:('M','The two labels were shortened to wiped and seen.'),
  7:('U','Records Thursday and the graph edits. Importance of the evidence is implicit.'),
  8:('M','Both edges from the hearing lack their labels.'),
  9:('M','A label drops ask and the name loses its closing bracket.'),
  10:('M','Stores Tomas but omits both labels and the correction.'),
  11:('M','Several label corrections remain undone.'),
  12:('M','Omits scheduled Tuesday and repeats the name question.'),
  13:('M','Leaves the explicitly requested bracket change undone.'),
  14:('M','Only asks for a name.'),
  15:('M','Only asks for a name.'),
  17:('M','Repeats the name question despite an explicit answer.'),
  18:('M','Only asks for a name.'),
  20:('P','Cancels the pending edit. Creates and links the timeline.'),
  21:('P','Both requested timeline edges have the right labels and style.'),
  22:('M','Only asks for a name.'),
  23:('M','Two labels and the correction are missing.'),
  24:('M','Adds the letter but skips both prior labels.'),
  25:('M','All five requested labels are truncated.'),
  26:('M','Three corrections applied. Two labels and a rename are missing.'),
  27:('M','New edges have no labels.'),
  28:('M','Two labels are truncated. The letterhead detail is missing.'),
  29:('M','New labels are shortened to assigned and called.'),
  30:('M','Old labels remain incomplete.'),
  31:('M','Replaces two incorrect labels with other fragments.')},
 9:{
  1:('P','Two placements and connections. Labels preserve the article.'),
  3:('M','Missing the placement to the right for Supply Tent.'),
  5:('P','Both placements, three connections and the colour change.'),
  6:('U','Writes Marco. A single unknown answer leaves two questions indistinct.'),
  7:('P','Three placements and four requested connections.'),
  11:('P','Places the booth above the pond and connects it to the stage.'),
  13:('P','Both placements and three connections. Directions unspecified.'),
  14:('M','Generic clarification omits the requested factual answers.'),
  17:('P','Both placements and both connections.'),
  21:('P','Both placements and both connections. Drop-Off is normalized to Drop Off.'),
  23:('P','Both placements and both connections.'),
  24:('M','Stores Mateo but no useful answer to either question.'),
  25:('P','Both placements and both connections.'),
  26:('M','A later clarification replaces the answer about Mateo.'),
  27:('P','Both placements and both connections.'),
  29:('P','Both placements and both connections.'),
  31:('P','Both placements and both connections.')}
}


def main():
    rows=[]
    with subprocess.Popen(['node',Path(__file__).with_name('positions.mjs')],text=True,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE) as worker:
        for suffix,decisions in notes.items():
            edition=Edition(data/f'simulated-conversation-human-continue-2-{suffix}-v1')
            (meta,g),=edition.sessions()
            assert len(g['turns'])==32 and edition.info['purpose']=='training'
            assert meta['session'].startswith({8:'810be855',9:'22244616'}[suffix])
            found=set()
            seen={}
            for i,u in enumerate(g['turns']):
                r=u['row']
                assert i==int(r['turn'])
                if r['error']:
                    assert r['before']==r['after'] and not r['program']
                    verdict,why=('reader' if r['reader_error'] else 'rollback'),r['error']
                else:
                    verdict,why=decisions[i]
                    found.add(i)
                if r['syntax']:
                    attempts=u['attempts']
                    y=measure(r,attempts)
                    brief=[{k:a[k] for k in ('action','result','error','stop')} for a in attempts]
                    print(json.dumps(dict(attempts=brief,**{k:r[k] for k in (
                        'text','before','after','syntax','response','error','positions')})),file=worker.stdin,flush=True)
                    assert y==json.loads(worker.stdout.readline())
                    prior,wires=y['prior'],y['state']
                    seen[r['before']]=prior,wires
                    fits=int(r['positions'])<=y['limit']
                else:
                    assert r['reader_error'] and not u['attempts']
                    prior=wires=fits=''
                rows.append(dict(source=edition.stamp['source'],session=meta['session'],turn=i,
                    prior=prior,wires=wires,positions=r['positions'] if r['syntax'] else '',fits=fits,
                    verdict=verdict,note=why))
            assert found==decisions.keys()
            for u,row in zip(g['turns'],rows[-32:],strict=True):
                if row['verdict']=='reader':
                    # Rejected input left the world unchanged. Its next readable
                    # turn has exactly that same serialized state.
                    row['prior'],row['wires']=seen[u['row']['before']]
                row['both']=row['prior']>=10 and row['wires']>100
        worker.stdin.close()
        assert worker.wait()==0
    save('continuations.csv',rows)
    for flag in ('P','U','M','rollback','reader'):
        selected=[r for r in rows if r['verdict']==flag]
        print(flag,len(selected),sum(r['both'] for r in selected),sum(bool(r['fits']) and r['both'] for r in selected))


if __name__=='__main__':main()
