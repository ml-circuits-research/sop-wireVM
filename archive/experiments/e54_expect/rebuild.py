"""Validate the two independent construction runs and publish reproducible source tables."""
import csv,gzip,json,filecmp
from build_table import FILES,ROOT,STAGE,digest
from experiments.e37_planning.export import publish


def check():
    folder=STAGE/'a'
    meta=json.loads((folder/'manifest.json').read_text())
    earlier=json.loads((ROOT/'training-literal.json').read_text())
    assert filecmp.cmp(folder/'manifest.json',STAGE/'b'/'manifest.json',shallow=False)
    published={}
    csv.field_size_limit(16*1024*1024)
    for name in FILES:
        path=folder/(name+'.csv.gz')
        assert filecmp.cmp(path,STAGE/'b'/path.name,shallow=False)
        assert digest(path)==meta['files'][name]['sha256']
        if name in ('expectations','global','heads'):
            assert earlier['files'][name]==meta['files'][name]
        if name in ('expectations','replies'):
            with gzip.open(path,'rt') as f:
                reader=csv.reader(f)
                header=next(reader)
                data=list(reader)
            assert len(data)==meta['files'][name]['rows']
            assert all(int(row[-2])==len(set(row[-1].split()))>=2 for row in data)
            if name=='replies':
                # Keep the external CSV readable with the default field limit.
                citations=[[n,*ref.split('/')] for n,row in enumerate(data) for ref in row[-1].split()]
                published['reply_sources']=publish('toolVSS/expect-reply-sources-v1',
                    ['row','module','uid','person_x','speaker','turn','sentence'],citations)
                header=['row',*header[:-1]]
                data=[[n,*r[:-1]] for n,r in enumerate(data)]
            published[name]=publish('toolVSS/expect-'+name+'-v1',header,data)
    meta['identical_reconstructions']=True
    meta['dataset_manifests']=published
    (ROOT/'table.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
    print(published)


if __name__=='__main__':
    check()
