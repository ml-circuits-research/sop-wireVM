"""Show full public traces, including failures. Selection happened after scoring."""
from collections import defaultdict
from wording_archive import items
from wording_test import HERE,test

SELECTED=[
 ('pair-0','marire','Aceleași nume, cerere de mărire'),
 ('pair-1','destinatie','Aceleași nume, altă destinație'),
 ('web-2','culoare','Cerere WebMeet cu formulă de politețe'),
 ('quiet-0','comentariu','Un comentariu fără editare'),
 ('quiet-18','tiparire','Cererea de tipărire a devenit etichetă'),
 ('pair-10','intrebare','Asistentul întreabă de sursa deja precizată'),
 ('verb-3','grup','Operație bună, nume greșit')]


def examples():
    where=HERE/'wording-examples'
    where.mkdir(exist_ok=True)
    page=['# Dialoguri din proba cu formulări noi','',
          'Modelul extins a încheiat corect 63 din 128 de dialoguri. Exemplele au fost alese după evaluare.<br>',
          'Prima pereche păstrează aceleași obiecte și schimbă numai ultima comandă.<br>',
          'Ultimele trei cazuri arată eșecuri. Desenul este rezultatul efectiv la oprire, inclusiv la un eșec.','']
    tasks={t.uid:t for t in test()}
    events=defaultdict(list)
    outcomes={r['uid']:r for r in items('runs-svg') if r['policy']=='expanded'}
    for row in items('runs'):
        if row['policy']=='expanded':
            events[row['uid']].append(row)
    for uid,filename,title in SELECTED:
        row=outcomes[uid]
        task=tasks[uid]
        (where/(filename+'.svg')).write_text(row['svg'])
        desc=' · '.join(f'obj{i} {label} / {shade}' for i,(label,shade) in enumerate(task.nodes,1))
        status='Reușit' if row['success']=='1' else 'Eșec'
        page.extend(['## '+title,'',f'**{status}** · `{uid}` · {desc}','','| Mesaj primit | Apel ales | Rezultat |',
                     '|---|---|---|'])
        for r in events[uid]:
            page.append('| '+r['user']+' | `'+r['action']+'` | '+r['response']+' |')
        page.extend(['',f'![{title}]({filename}.svg)',''])
    (where/'README.md').write_text('\n'.join(page))


if __name__=='__main__':
    examples()
