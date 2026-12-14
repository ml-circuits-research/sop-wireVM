"""Additional public word and reasoning challenges, evaluation only."""
import sys,json,hashlib
from fetch import work,root,sources,get,path
import pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
bank=('analogical_similarity','english_proverbs','metaphor_understanding','irony_identification','logical_deduction','riddle_sense')
def register():
    for n in bank:
        sources[n]=('tasksource/bigbench','b8ee34693560a13a9feac6aa5540449e18b7eddb',n+'/validation-00000-of-00001.parquet')
    for n in ('SP','WP'):
        sources['BrainTeaser-'+n]=('tasksource/brainteasers','0d34315c116506cc9fdc5b4aa54bb72fa2959dc5',n+'/train-00000-of-00001-7c8d4548c46e0716.parquet')
    return [*bank,'BrainTeaser-SP','BrainTeaser-WP']
if __name__=='__main__':
    names=register()
    with ThreadPoolExecutor(5) as pool:out=dict(pool.map(get,names))
    (root/'verbal.json').write_text(json.dumps(out,indent=2)+'\n')
    for n in names:
        d=pq.read_table(path(n))
        print(n,len(d),d.column_names,str(d[0:1].to_pylist()[0])[-110:])
