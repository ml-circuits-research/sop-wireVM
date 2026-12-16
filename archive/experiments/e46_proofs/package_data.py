"""Publish only replayed argument traces linked to their original, fixed E44 groups."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

from run import ROOT, WORK, HEADER, inputs, require, rows
from experiments.e37_planning.export import publish
from experiments.e45_meaning.panel import BASE
from wirevm import parse
from wirevm.corpus import multiline
from wirevm.converse import open_chat
from wirevm.tools.proofs import certify
from wirevm.tools.answer_match import compose, same_category_answer
from wirevm.tools.ontology import Inference


def verify(records):
    engine = Inference()
    bot = open_chat(strategy='toolVSS')
    for r,record in zip(rows(),records,strict=True):
        group,branch,calls,support,edges,text,output = record
        require((group,branch)==(r['group'],r['branch']), 'unexpected source group')
        facts,q = inputs(r)
        vm,evidence = certify(engine,facts,q,parse(multiline(calls)))
        source = [w.id for w in vm.support(vm.answer_wire)
                  if w.id in vm.proof and 'source' in vm.proof[w.id]]
        path = [edge for entry in vm.proof.values() for edge in entry.get('edges',[])]
        require(source==support.split() and path==edges.split(),'incorrect proof dependencies')
        require(compose(vm,q)==text,'incorrect realization')
        surface = bot.surfaces.get(text)
        require(surface and surface['output']==text and surface['sop']==multiline(output),
                'bad rendered circuit')
        require(same_category_answer(multiline(r['output']),surface['sop'],evidence,engine),
                'unverified meaning')


def package():
    with (WORK/'traces.csv').open() as f:
        header,*records = csv.reader(f)
    report = json.loads((ROOT/'results.json').read_text())
    require(header==HEADER and len(records)==report['schema_accepted']==1000,'incomplete run')
    verify(records)
    name = 'proofs-v1'
    digest = publish('toolVSS/'+name,header,records)
    target = BASE.parent/name
    manifest = gzip.decompress((target/'manifest.csv.gz').read_bytes())
    require(hashlib.sha256(manifest).hexdigest()==digest,'manifest hash')
    restored = []
    for part in csv.DictReader(manifest.decode().splitlines()):
        data = gzip.decompress((target/part['part']).read_bytes())
        require(hashlib.sha256(data).hexdigest()==part['sha256_uncompressed'],'part hash')
        columns,*batch = csv.reader(io.StringIO(data.decode()))
        require(columns==header and len(batch)==int(part['records']),'part shape')
        restored.extend(batch)
    require(restored==records,'changed after compression')
    hashes = {'bindings-v1':hashlib.sha256(gzip.decompress((BASE/'manifest.csv.gz').read_bytes())).hexdigest(),
              name:digest}
    (ROOT/'manifests.json').write_text(json.dumps(hashes,indent=2)+'\n')
    print(len(records),hashes)


if __name__=='__main__':
    package()
