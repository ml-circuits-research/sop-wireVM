"""Compare isolated turns while preserving the archive, action and explanation of any refusal."""
from collections import Counter,defaultdict
import csv,io,itertools,json,sys
from sample_persona import P,WORK,publish,published,digest
from wirevm.corpus import multiline
from wirevm.toolvss import ToolChat
from train_ground import restore
from experiments.e60_intents.train import rows,NAMES
from intervals import compare

ARMS = ('original','verified')


def inputs():
    src = json.loads((P/'sample.json').read_text())
    spec = json.loads((P/'readings.json').read_text())
    groups = itertools.groupby(published(spec['domain'],spec['sha']),lambda r:r['uid'])
    for r,(u,records) in zip(published(src['domain'],src['sha']),groups,strict=True):
        assert u==r['uid']
        yield u,r['text'],[multiline(a['syntax']) if a['syntax'] else None for a in records]


def answer(bot,graphs):
    bot.reset()
    reply = bot.respond(dict(circuits=graphs))
    act = bot.explanation.get('act','')
    reason = ' / '.join(m for a,m in bot.explanation.get('refused',[]) if a.startswith('self-'))
    if act.startswith('self-'):
        assert bot.evidence[0]=='persona'
    return [act,reply['text'],reason]


def run_soda(code):
    if code=='original':
        b = restore()
    else:
        from fit_persona import archive
        b = archive()
    bot = ToolChat(io.BytesIO(b))
    out = []
    for uid,text,graphs in inputs():
        act,response,why = answer(bot,graphs)
        out.append([uid,act,response,why])
    assert len(out)==5000
    name = WORK/(code+'.csv')
    with name.open('w') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerows(out)
    print(code,Counter(r[1] for r in out if r[1].startswith('self-')),flush=True)


def paired():
    streams = []
    for arm in ARMS:
        with (WORK/(arm+'.csv')).open() as f:
            streams.append(list(csv.reader(f)))
    all_rows,focus = [],[]
    tally = defaultdict(Counter)
    for (u,text,graphs),left,right in zip(inputs(),*streams,strict=True):
        assert left[0]==right[0]==u
        record = [u,*left[1:],*right[1:]]
        all_rows.append(record)
        if any(row[1].startswith('self-') for row in (left,right)) or left[1:3]!=right[1:3]:
            focus.append([u,text,*record[1:]])
        for tag,row in zip(ARMS,[left,right]):
            tally[tag].update(n=1,persona=int(row[1].startswith('self-')),blank=int(not row[2]),
                              question=int('?' in row[2]),unread=int(not all(graphs)))
    header = ['uid']+[tag+'_'+k for tag in ARMS for k in ['act','reply','reason']]
    with (P/'soda-changes.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['uid','text',*header[1:]])
        w.writerows(focus)
    domain = 'toolVSS/persona-e75-paired-v1'
    out = dict(counts=tally,changed=sum(r[1:3]!=r[4:6] for r in all_rows),domain=domain,sha=publish(domain,header,all_rows))
    (P/'soda.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out)


if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='paired':
            paired()
        else:
            run_soda(op)
