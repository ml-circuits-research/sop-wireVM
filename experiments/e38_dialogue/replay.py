"""Independent replay of every published trace on fresh input and prior confirmed turns."""
import csv,gzip,hashlib,sys
from pathlib import Path
from pilot import *
from wirevm.corpus import multiline

def replay():
    folder='dialogue-memory-e38-v2'
    from wirevm.corpus import ROOT
    archive=ROOT.parent.parent/'sop-llm-dataset/dataset'/folder
    pin=(ROOT/folder/'manifest.csv').read_bytes()
    assert gzip.decompress((archive/'manifest.csv.gz').read_bytes())==pin
    history={}
    last=None
    counts=Counter()
    with (base/'runs.jsonl').open('w') as f:
        for part in csv.DictReader(pin.decode().splitlines()):
            raw=gzip.decompress((archive/part['part']).read_bytes())
            assert hashlib.sha256(raw).hexdigest()==part['sha256_uncompressed']
            assert raw.count(b'\n')==int(part['records'])+1<=1000
            for row in csv.DictReader(raw.decode().splitlines()):
                if last!=row['session']:
                    history={}
                    last=row['session']
                vm=machine(kb,history,multiline(row['syntax']),int(row['turn']))
                calls=parse(multiline(row['calls']))
                for call in calls:
                    vm.step(call)
                    counts[call.type]+=1
                assert vm.halted
                out=commit(vm,dict(history) if row['task']=='question' else history)
                assert out==multiline(row['output'])
                text=next(w.get('text') for w in vm.wmem.values() if w.type=='dialog.ready')
                assert cert[text]['output']==row['response']
                assert canonical(out)==canonical(cert[text]['sop'])
                f.write(json.dumps(serialize(vm.circuit()))+'\n')
                counts['runs']+=1
    (root/'replayed.json').write_text(json.dumps(counts,indent=2)+'\n')
    print(counts)

if __name__=='__main__':
    replay()
