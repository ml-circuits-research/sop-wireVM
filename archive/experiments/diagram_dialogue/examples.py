"""Render selected traces from the published corpus, without running a policy."""
from collections import defaultdict
from scenarios import HERE
from archive import read

def main():
    folder=HERE/'examples'
    folder.mkdir(exist_ok=True)
    page=['# Trasee complete și desenele livrate','',
          'Căutarea este internă. Mesajele asistentului sunt confirmări sau întrebări ale editorului. '
          'Am ales exemplele după evaluare, ca să se poată vedea și greșelile.','']
    for part,source,which in [
        ('test','runs',[(0,'grup','O destinație lipsă'),(24,'unul','Un singur nod albastru'),
                   (26,'doua','Aceeași cerere cu două noduri albastre')]),
        ('webmeet','webmeet-runs',[(542,'conexiune','WebMeet · conexiune reușită'),
                                  (543,'greseala','WebMeet · grup creat în locul unei săgeți')])]:
        initial={r['uid']:r['nodes'] for r in read(part) if r['turn']=='0'}
        events=defaultdict(list)
        for row in read(source):
            if row['policy']=='trained':
                events[row['uid']].append(row)
        finals=[r for r in read(source+'-svg') if r['policy']=='trained']
        for j,key,name in which:
            final=finals[j]
            uid=final['uid']
            (folder/(key+'.svg')).write_text(final['svg'])
            nodes=' · '.join('obj'+str(i)+' '+p.replace('=',' / ') for i,p in enumerate(initial[uid].split('|'),1))
            page.extend(['## '+name,'','Identificator `'+uid+'`','',nodes,'',
                         '| Cerere | Alegere | Rezultat public |','|---|---|---|'])
            for row in events[uid]:
                page.append('| '+row['user']+' | `'+row['action']+'` | '+row['response']+' |')
            verdict='Reușit' if final['success']=='1' else 'Eșec'
            page.extend(['','**'+verdict+'**','','!['+name+']('+key+'.svg)',''])
    (folder/'README.md').write_text('\n'.join(page))

if __name__=='__main__':
    main()
