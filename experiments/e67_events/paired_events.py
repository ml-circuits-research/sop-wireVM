"""Compare E66 with proposal-only and full E67 on fixed replays."""
from collections import Counter
import csv,io,json
from compare import panel,soda,score,catalog
from compare_frames import long
from wirevm.toolvss import ToolChat
from assemble_events import build,base,ROOT,WORK
from evaluate import evaluate,blind


def run():
    models=[ToolChat(io.BytesIO(data)) for data in (base('e63'),build(False),build())]
    report={}
    for name,fn in [('soda',soda),('scripts',panel),('long',long)]:
        items=list(fn())
        summary=report[name]={}
        results=[]
        for tag,bot in zip(['e66','proposals','full'],models):
            counts,records=score(bot,items)
            counts['evidence']=sum(r[-1]=='event-evidence' for r in records)
            counts['changed']=sum(a!=b for a,b in zip(results[0],records)) if results else 0
            summary[tag]=counts
            results.append(records)
            print(name,tag,counts,flush=True)
        with (ROOT/(name+'-changes.csv')).open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['session','turn','user','e66','action','proposals','proposal_action','full','full_action'])
            for row,a,b,c in zip(items,*results,strict=True):
                assert a[:2]==b[:2]==c[:2]==row[:2]
                if a!=b or b!=c:
                    w.writerow([*a[:2],row[2] if isinstance(row[2],str) else row[2]['text'],*a[2:],*b[2:],*c[2:]])
    report['catalog']=catalog(models[-1])
    (ROOT/'paired.json').write_text(json.dumps(report,indent=2)+'\n')
    path=WORK/'toolVSS-e67-full.zip'
    evaluate(path,path.stem,ROOT)
    blind(path.stem,ROOT,670013,'toolVSS-e66-e63',ROOT.parent/'e66_reactions/e63')


if __name__=='__main__':
    run()
