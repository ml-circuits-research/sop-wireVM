"""Verify both publications directly, then replay the source recipes to a temporary folder."""
from pathlib import Path
from collections import Counter
from tempfile import TemporaryDirectory
import csv,gzip,json,os,subprocess,sys
from circuits.edition import digest
from publish import write

root=Path(__file__).resolve().parent
dataset=Path(os.environ.get('SOP_LLM_DATASET','../sop-llm-dataset'))/'dataset/assistant/editor-capabilities-v1'
def check(part,source):
    folder=dataset/part
    report=json.loads((root/(part+'.json')).read_text())
    assert digest((folder/'manifest.csv').read_bytes())==report['manifest']
    signatures=set()
    counts=Counter()
    with (folder/'manifest.csv').open() as f:
        records=list(csv.DictReader(f))
    assert {r['path'] for r in records}=={p.name for p in folder.glob('*.csv.gz')}
    for m in records:
        signatures.add((m['schema'],m['menu']))
        raw=gzip.decompress((folder/m['path']).read_bytes())
        assert digest(raw)==m['sha256'] and raw.count(b'\n')==int(m['rows'])+1<=1000
        counts[m['split']]+=int(m['rows'])
    for k,n in counts.items():assert n==report['counts'][k+'.turns']
    with TemporaryDirectory() as out:
        with subprocess.Popen([sys.executable,str(root/source),'--'+part],stdout=subprocess.PIPE) as producer:
            with subprocess.Popen(['node',str(root/'verify.mjs'),'--library'],stdin=producer.stdout,
                                  stdout=subprocess.PIPE) as executor:
                producer.stdout.close()
                actual=write(part,Path(out),map(json.loads,executor.stdout))
                if actual!=report:raise ValueError('Replay metrics changed')
                if executor.wait() or producer.wait():raise ValueError('Incomplete replay')
        assert (Path(out)/part/'manifest.csv').read_bytes()==(folder/'manifest.csv').read_bytes()
    return signatures
if __name__=='__main__':
    stamps=check('identity','sources.py')|check('knowledge','knowledge.py')
    stamps|=check('implicit','sources.py')|check('paired','knowledge.py')
    if len(stamps)!=1:raise ValueError('Different schema or menu')
