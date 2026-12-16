"""Audit local provider receipts offline and retain a compact inventory of the cache outside Git."""
import csv,gzip,io
from collections import Counter
from gateway import HOME,read,key,sha256


def audit():
    # Take the downstream file lists first. Workers add receipts before downstream files.
    checked=list((HOME/'checked').glob('*.gz'))
    candidates=list((HOME/'candidates').glob('*.gz'))
    raw={}
    inventory=io.StringIO(newline='')
    csvout=csv.writer(inventory,lineterminator='\n')
    csvout.writerow(['sha256_request','sha256_file','job','provider','purpose','prompt_tokens','completion_tokens'])
    counts=Counter()
    for path in sorted((HOME/'raw').glob('*/*.json.gz')):
        data=read(path)
        engine=data['engine']
        identity=data['id']
        assert identity==key([engine,data['request']])==path.name.split('.')[0]
        assert engine==path.parent.name and data['response']['choices']
        assert identity not in raw
        raw[identity]=engine
        prompt=data['request']['messages'][0]['content']
        role='screen' if prompt.startswith('You check English') else 'generate' if prompt.startswith('Write alternative') else 'probe'
        usage=data['response'].get('usage') or {}
        csvout.writerow([identity,sha256(path.read_bytes()).hexdigest(),data['job'],engine,role,
                         usage.get('prompt_tokens',''),usage.get('completion_tokens','')])
        counts[engine+'.'+role]+=1
    decisions=Counter()
    for path in candidates:
        data=read(path)
        assert raw[data['raw']]==data['engine'] and data['raw']==path.name.split('.')[0]
    for path in checked:
        v=read(path)
        assert v['valid'] and v['control'] and raw[v['raw']]==v['judge']
        assert v['judge']!=raw[v['batch']]==v['writer'] and v['batch']==path.name.split('.')[0]
        for row in read(HOME/'candidates'/path.name)['rows']:
            bad=v['verdicts'].get(row['id'],[])
            assert len(set(bad))==len(bad)
            decisions['screened']+=len(row['text'])
            decisions['rejected']+=len(bad)
    csvdata=inventory.getvalue().encode()
    name='receipts-'+str(len(raw))+'-'+sha256(csvdata).hexdigest()[:12]+'.csv.gz'
    path=HOME/name
    path.write_bytes(gzip.compress(csvdata,mtime=0))
    assert gzip.decompress(path.read_bytes())==csvdata
    print(name,dict(counts),dict(decisions),len(checked),'checked batches')

if __name__=='__main__':audit()
