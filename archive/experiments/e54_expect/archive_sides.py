"""Publish the checked SODA references and syntax once, with separate construction and test links."""
import csv,gzip,json,hashlib
from read_sides import ROOT,WORK,Readings
from experiments.e37_planning.export import publish

def escaped(text):
    return text.replace('\\','\\\\').replace('\n','\\n').replace('\r','\\r')


def main():
    meta=json.loads((ROOT/'stage1.json').read_text())
    assert meta['passed']
    inputs={}
    reader=Readings('spacy-direct')
    assert reader.cache_key==meta['reader'] and len(reader.known)==meta['distinct_texts']
    texts=sorted(reader.known)
    indices={s:i for i,s in enumerate(texts)}
    def save(domain,header,rows):
        name='toolVSS/expect-'+domain+'-v1'
        digest=publish(name,header,rows)
        inputs[name]=dict(rows=len(rows),manifest_sha256=digest)
        print(name,len(rows),digest,flush=True)
    save('syntax',['id','text','sop'],[[i,escaped(s),(reader.known[s] or '').replace('\n',' ')] for i,s in enumerate(texts)])
    modules=list(csv.DictReader((ROOT/'modules.csv').open()))
    for start,end,domain in [(0,120,'construction'),(120,145,'test')]:
        rows=[]
        for i in range(start,end):
            file=WORK/f'linked-{i:03}.csv.gz'
            assert hashlib.sha256(gzip.decompress(file.read_bytes())).hexdigest()==modules[i]['links_digest']
            for r in csv.DictReader(gzip.open(file,'rt')):
                rows.append([i,r['uid'],r['row'],r['original_index'],r['speaker'],indices[r['head']],
                             r['relation'],indices[r['tail']],r['valid']])
        save(domain,['module','uid','parquet_row','original_index','person_x','head_id','relation','tail_id','usable'],rows)
    (ROOT/'inputs.json').write_text(json.dumps(inputs,indent=2)+'\n')


if __name__=='__main__':
    main()
