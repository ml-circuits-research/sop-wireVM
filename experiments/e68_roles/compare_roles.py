"""Audit E66, E67 and the constrained E68 on the frozen scripts and replays."""
import csv,io,json,sys
from assemble_roles import ROOT,WORK,build,base
from assemble_reactions import build as original
from wirevm.toolvss import ToolChat
from wirevm.converse import read_turns
from compare import panel,score,soda,catalog
from compare_frames import long
from evaluate import evaluate,blind


def compare(pooled):
    directory=ROOT/'pooled' if pooled else ROOT
    directory.mkdir(exist_ok=True)
    last='e68b' if pooled else 'e68'
    models=[ToolChat(io.BytesIO(archive)) for archive in (original('e63'),base(),build(pooled=pooled))]
    report={}
    for name,fn in [('soda',soda),('scripts',panel),('long',long)]:
        examples=list(fn())
        outputs=[]
        section=report[name]={}
        for tag,bot in zip(['e66','e67',last],models):
            counts,rows=score(bot,examples)
            counts['evidence']=sum(row[-1]=='event-evidence' for row in rows)
            outputs.append(rows)
            counts['evidence_changed']=sum(b[-1]=='event-evidence' and a[2]!=b[2] for a,b in zip(outputs[0],rows))
            counts['changed']=sum(a[2]!=b[2] for a,b in zip(outputs[0],rows))
            section[tag]=counts
            print(name,tag,counts,flush=True)
        with (directory/f'{name}-changes.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['uid','turn','input','e66','act66','e67','act67',last,'act'+last[1:]])
            for item,x,y,z in zip(examples,*outputs,strict=True):
                assert item[:2]==x[:2]==y[:2]==z[:2]
                if x!=y or x!=z:
                    w.writerow([*x[:2],item[2] if isinstance(item[2],str) else item[2]['text'],*x[2:],*y[2:],*z[2:]])
    report['catalog']=catalog(models[-1])
    (directory/'paired.json').write_text(json.dumps(report,indent=2)+'\n')
    path=WORK/f'toolVSS-{last}.zip'
    evaluate(path,path.stem,directory)
    blind(path.stem,directory,680013,'toolVSS-e66-e63',ROOT.parent/'e66_reactions/e63')
    ts=['I bought two tickets.', 'I am looking at the moon.', 'I am looking forward to a trip.',
        'I am looking for a car.', 'I started learning the piano.', 'I got a new car.', "It's my birthday.",
        'I got a letter from an old friend.', 'I read two books.', "I'm reading the paper.",
        'I had a strange dream about a ship.', 'I have been playing for five years.',
        'I want to tell you something.','I was reading a book.','I went to Paris yesterday.',
        "I'm writing a novel.",'I have some good news!','I am an alien.']
    models[0].reader.read(ts)
    with (directory/'probes.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['input','e66','e67',last,'structure','matching_contexts'])
        for text in ts:
            entry=read_turns([text],reader=models[0].reader)[0]
            result=[]
            for bot in models:
                bot.reset()
                result.append(bot.respond(entry)['text'])
            details=models[-1].explanation.get('elicitation',{})
            w.writerow([text,*result,details.get('structure'),details.get('matching_contexts')])


if __name__=='__main__':
    compare("--pooled" in sys.argv)
