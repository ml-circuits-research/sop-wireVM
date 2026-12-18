"""Exercise actual combined weights, e66-e63 decoder and ResultSession on controlled rows."""
import argparse
from pathlib import Path
import json


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--parent',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    from automatic import load
    from wirevm.toolvss import ToolChat
    from wirevm.tools.effects import LocalMap,ResultSession
    from wirevm.tools.labyrinth.effects_bridge import ResidualSession
    from hashlib import sha256

    parent=Path('experiments/e66_reactions/models.json')
    if sha256(args.parent.read_bytes()).hexdigest()!=json.loads(parent.read_text())['e63']['sha256']:
        raise ValueError('use the pinned E66-e63 parent')
    bot=ToolChat(args.parent)
    queries={'name':'What is my name?','city':'What is my city?'}
    syntax={u:bot.reader.known[u] for u in queries.values()}
    idx=LocalMap(queries,syntax)
    # One calibration example per field, same wording as probe, different values.
    for k,u in queries.items():
        row=dict(name='Leo',city='Roma')
        idx.observe(syntax[u],[row],[],row[k]+'.')
    vocab,net=load('combined')
    session=ResultSession(bot,idx,vocab,net)
    rows=[dict(name='Ada',city='Rome'),dict(name='Borel',city='Campbell')]
    same=[dict(r,city='Rome') for r in rows]
    query=queries['city']
    sop=syntax[query]
    results=[]
    for case,data,allowed,choice,want in [
            ('common',same,['name'],None,'Rome.'),
            ('ambiguous-A',rows,['name'],'Ada','Rome.'),
            ('ambiguous-B',rows,['name'],'Borel','Campbell.'),
            ('reordered',rows[::-1],['name'],'Borel','Campbell.'),
            ('hidden-pivot',rows,[],None,None),
            ('invalid-choice',rows,['name'],'Other',None),
            ('revision',rows,['name'],'Ada',None),
            ('missing',[dict(name='Ada'),dict(name='Borel')],['name'],None,None),
            ('partial',[dict(name='Ada'),rows[1]],['name'],'Ada',None)]:
        bot.reset()
        session.attach(data,[])
        before=session.ask(query)
        targets=session.proposed
        if targets!=('city',):
            raise AssertionError('the recorded combined model must select city')
        bot.reset()
        session.attach(data,[])
        nav=ResidualSession(session,public=allowed)
        start=nav.start(sop)
        result=start
        if choice:
            if start['status']!='clarify' or bot.history or bot.index:
                raise AssertionError('must pause before any commitment')
            if case=='revision':
                session.attach(same,[])
            result=nav.choose(choice)
        if result.get('text')!=want or bot.index!=(2 if want else 0):
            raise AssertionError((case,result))
        if want and (not result['grounded'] or result['source']!=session.source):
            raise AssertionError('lost proof')
        results.append(dict(case=case,projection=targets,baseline=before.get('text') or before['reason'],
                       initial=start['status'],final=result.get('text') or result['reason'],
                       committed=bot.index==2,events=nav.events))
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x') as f:
        json.dump(dict(scope='Constructed rows, one calibration demonstration per field, scripted UI choices, no natural dialogue score.',
                       cases=results),f,ensure_ascii=False,indent=2)
    print([(r['case'],r['baseline'],r['final']) for r in results])


if __name__=='__main__':
    main()
