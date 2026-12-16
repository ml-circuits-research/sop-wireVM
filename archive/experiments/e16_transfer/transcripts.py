"""Small side-by-side transcripts for human review. Keep complete sessions and per-turn grades."""
import csv,sys
from plausible import root,cases,read,inspect

def write(wave,dest):
    paths={'public':'social/{}-greedy','direct':f'wave-{wave}/focused/{{}}-greedy',
           'search':f'wave-{wave}/focused/{{}}-rerank'}
    w=csv.writer(dest,lineterminator='\n')
    w.writerow(['panel','session','turn','user',*[col for key in paths for col in (key,key+'_rating')]])
    for panel in ('short','long','fresh'):
        grades=read(panel)
        prompts=cases(panel)
        sizes={u['session'] for u in prompts if u['group']!='social'}
        table={}
        for key,template in paths.items():
            for u,_,[(uid,answer)] in inspect(panel,template.format(panel)):
                label=grades[uid] if answer else 'missing'
                assert not any(c in answer for c in '\r\n')
                table[key,u['session'],u['turn']]=answer,label
        for u in prompts:
            if u['session'] in sizes:continue
            row=[panel,u['session'],u['turn'],u['user']]
            for key in paths:row.extend(table[key,u['session'],u['turn']])
            w.writerow(row)
if __name__=='__main__':write(int(sys.argv[1]),sys.stdout)
