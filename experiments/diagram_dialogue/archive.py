"""Publish modular CSVs, or restore frozen reader outputs and the recorded independent reference."""
import csv,gzip,io,sys,json,hashlib,os
from pathlib import Path
from dataclasses import asdict

from experiments.e37_planning.export import publish
from scenarios import WORK,frozen,Task
from fit import paths
import webmeet

ROOT='toolVSS/diagram-dialogue-v1/'
BASE=Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset'/ROOT


def write(part,columns,rows):
    print(part,len(rows),publish(ROOT+part,columns.split(),rows))


def read(part):
    manifest=Path('dataset')/ROOT/part/'manifest.csv'
    for block in csv.DictReader(io.StringIO(manifest.read_text())):
        data=gzip.decompress((BASE/part/block['part']).read_bytes())
        assert hashlib.sha256(data).hexdigest()==block['sha256_uncompressed']
        items=list(csv.DictReader(io.StringIO(data.decode())))
        assert len(items)==int(block['records'])<=999
        yield from items


def publish_all():
    test,inputs=frozen('test')
    external,transfer=webmeet.load()
    observations=[]
    snapshots=[]
    def store(split,t,reason='',file='',record=''):
        nodes='|'.join('='.join(x) for x in t.nodes)
        for i,step in enumerate(t.turns):
            snapshots.append([split,t.uid,t.family,t.style,nodes,i,step['text'],'|'.join(step['change']),
                step.get('selector',''),step.get('question',''),step.get('reply',''),int(step.get('correction',False)),
                reason,file,record])
    for task,path,reason in paths(4096):
        store('train',task,reason or '')
        for frame,positive in path:
            observations.append([task.uid,len(frame.history),'|'.join(x for x,_ in frame.messages),
                frame.question,'pending' if frame.found is None else '|'.join(frame.found),
                '|'.join(h[1] for h in frame.history),'|'.join(positive)])
    head='split uid family style nodes turn text change lookup question reply prerequisite_edge excluded file record'
    write('training',head,snapshots)
    write('decisions','uid turn public_messages asked search_results previous_edits winning_options',observations)
    snapshots.clear()
    for task in test:
        store('test',task)
    write('test',head,snapshots)
    snapshots.clear()
    for task,file,idx in external:
        store('webmeet',task,'',file,idx)
    write('webmeet',head,snapshots)
    for part,terms in [('syntax',inputs),('webmeet-syntax',transfer)]:
        write(part,'text sop',[[t,(v or '').replace('\n','\\n')] for t,v in sorted(terms.items())])
    runs=json.loads((WORK/'runs.json').read_text())
    for part,groups in [('runs',runs),('webmeet-runs',{'trained':json.loads((WORK/'transfer.json').read_text())})]:
        events=[]
        ends=[]
        for name,items in groups.items():
            for item in items:
                uid=item['uid']
                for i,x in enumerate(item['turns']):
                    events.append([name,uid,i,x['turn'],x['user'],x['action'],x['status'],x['response'],
                                   x['error'],'|'.join(x['calls'])])
                ends.append([name,uid,item['family'],item['style'],item['success'],item['first'],item['svg']])
        write(part,'policy uid decision turn user action status response error calls',events)
        write(part+'-svg','policy uid family style success first svg',ends)


def restore():
    with (WORK/'readings.csv').open('w') as f:
        w=csv.DictWriter(f,['text','sop'],lineterminator='\n')
        w.writeheader()
        w.writerows(read('syntax'))
    tasks={}
    for row in read('webmeet'):
        task=tasks.setdefault(row['uid'],(Task(row['uid'],row['family'],row['style'],
            [p.split('=') for p in row['nodes'].split('|')],[]),row['file'],int(row['record'])))[0]
        step=dict(text=row['text'],change=row['change'].split('|'))
        if row['lookup']:
            step['selector']=row['lookup']
        if row['question']:
            step.update(question=row['question'],reply=row['reply'])
        task.turns.append(step)
    payload=dict(revision=webmeet.REV,records=[(asdict(t),p,i) for t,p,i in tasks.values()],
                 readings={r['text']:r['sop'].replace('\\n','\n') for r in read('webmeet-syntax')})
    (WORK/'webmeet.json').write_text(json.dumps(payload))
    records={r['uid']:dict(uid=r['uid'],family=r['family'],style=r['style'],success=int(r['success']),
                          first=r['first'],turns=[],svg=r['svg']) for r in read('runs-svg') if r['policy']=='reference'}
    for r in read('runs'):
        if r['policy']=='reference':
            item={k:r[k] for k in ('user','action','status','response','error')}
            item.update(turn=int(r['turn']),op=r['action'].split('(')[0],calls=r['calls'].split('|') if r['calls'] else [])
            records[r['uid']]['turns'].append(item)
    (WORK/'reference.json').write_text(json.dumps(list(records.values())))


if __name__=='__main__':
    if sys.argv[1:]==['restore']:
        restore()
    elif sys.argv[1:]==['publish']:
        publish_all()
    else:
        raise SystemExit('use restore or publish')
