"""Verify v1 manifests, bounded physical lines and lossless joins back to E54's link digests."""
import csv,gzip,hashlib,io,itertools,json,os,re
from pathlib import Path
from read_sides import ROOT
from wirevm.corpus import multiline

BASE=Path(os.getenv('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset'
META=json.loads((ROOT/'inputs.json').read_text())


def rows(domain):
    name='toolVSS/expect-'+domain+'-v1'
    folder=BASE/name
    manifest=gzip.decompress((folder/'manifest.csv.gz').read_bytes())
    assert manifest==(Path('dataset')/name/'manifest.csv').read_bytes()
    assert hashlib.sha256(manifest).hexdigest()==META[name]['manifest_sha256']
    assert manifest.count(b'\n')<=1000
    n=0
    for part in csv.DictReader(io.StringIO(manifest.decode())):
        raw=gzip.decompress((folder/part['part']).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==part['sha256_uncompressed']
        assert raw.count(b'\n')==1+int(part['records'])<=1000
        for row in csv.DictReader(io.StringIO(raw.decode())):
            n+=1
            yield row
    assert n==META[name]['rows']


def unescape(s):
    return re.sub(r'\\([\\nr])',lambda m:dict(n='\n',r='\r').get(m[1],m[1]),s)


def sides():
    for i,r in enumerate(rows('syntax')):
        assert i==int(r['id'])
        yield unescape(r['text']),multiline(r['sop'])


def verify():
    from link import FIELDS
    modules=list(csv.DictReader((ROOT/'modules.csv').open()))
    vocabulary=[t for t,sop in sides()]
    total=usable=0
    for domain in ('construction','test'):
        for index,group in itertools.groupby(rows(domain),lambda r:int(r['module'])):
            assert (index<120)==(domain=='construction')
            buf=io.StringIO()
            writer=csv.writer(buf,lineterminator='\n')
            writer.writerow(FIELDS)
            for r in group:
                total+=1
                usable+=int(r['usable'])
                writer.writerow([r['parquet_row'],r['original_index'],r['uid'],r['person_x'],
                                 vocabulary[int(r['head_id'])],r['relation'],vocabulary[int(r['tail_id'])],r['usable']])
            assert hashlib.sha256(buf.getvalue().encode()).hexdigest()==modules[index]['links_digest']
    print('verified',len(vocabulary),total,usable,flush=True)


if __name__=='__main__':
    verify()
