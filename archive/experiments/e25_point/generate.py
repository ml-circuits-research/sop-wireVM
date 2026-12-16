"""Free generation, identical local Python path, no teacher-forced assistant history."""
import sys,torch,json,time,os
from concurrent.futures import ProcessPoolExecutor
from panel import base,root,work,sessions
from wirevm.converse import Chat
from wirevm.sop import parse
def resolve(tag):
    if tag=='e18':return base/'models/e18/wave-22/brief/chat.zip'
    return base/'models/e25'/tag/'chat.zip'
def predict(spec):
    tag,policy,subset=spec
    torch.set_num_threads(1)
    bot=Chat(resolve(tag),recent=policy)
    rows=[]
    for domain,uid,users in subset:
        bot.reset()
        result=[]
        for u in users:
            # The same 88 positions of available input as the portable predictor.
            needed=1+sum(1 for _ in bot.codec.rows([u]))
            starts=[i for i,x in enumerate(bot.points) if (x==bot.codec.control('role:user')).all()]
            keep=next((i for i in starts if len(bot.points)-i+needed<=88),len(bot.points))
            bot.points=bot.points[keep:]
            bot.sources=bot.sources[keep:]
            out=bot.respond(u)
            out['trimmed']=keep
            result.append(out)
        rows.append([domain,uid,result])
    return rows
def run(tag):
    started=time.monotonic()
    policy=None
    actual=tag.removesuffix('-recent')
    if tag!=actual:
        params=json.loads((root/(actual+'-policy.json')).read_text())
        policy={k:params[k] for k in ('minimum','gap')}
    for _ in range(1200):
        if actual=='e18' or (root/(actual+'.json')).exists():break
        time.sleep(2)
    pool=sessions()
    jobs=int(os.getenv('EVAL_JOBS','4'))
    rows=[None]*len(pool)
    with ProcessPoolExecutor(jobs) as p:
        groups=p.map(predict,[(actual,policy,pool[j::jobs]) for j in range(jobs)])
        for j,result in enumerate(groups):rows[j::jobs]=result
    path=work/(tag+'-free.json')
    path.write_text(json.dumps(rows))
    print(tag,len(rows),sum(len(x) for _,_,x in rows),round(time.monotonic()-started,1),flush=True)
if __name__=='__main__':
    assert not torch.cuda.is_available()
    for tag in sys.argv[1:]:run(tag)
