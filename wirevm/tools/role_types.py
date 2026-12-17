"""Derive an optional conservative role vocabulary from the local WordNet noun index."""
from collections import defaultdict
import gzip
import os
from ..sop import parse
from hashlib import sha256
from pathlib import Path
from types import MappingProxyType


CATEGORIES=Path(__file__).resolve().parents[2]/'worlds/editor/wordnet.sop'


def consensus(lines,labels):
    """Every noun sense must be mapped and all must agree, including case variants."""
    senses=defaultdict(set)
    for line in lines:
        if not line or not line[0].isdigit():continue
        fields=line.partition('|')[0].split()
        category=labels.get(fields[1])
        for i in range(4,4+2*int(fields[3],16),2):
            word=fields[i].replace('_',' ').casefold()
            senses[word].add(category)
    return MappingProxyType({word:next(iter(s)) for word,s in senses.items() if len(s)==1 and None not in s})


def wordnet_root():
    return Path(os.environ.get('WIREVM_WORDNET',CATEGORIES.parent/'wordnet'))


def from_wordnet(root=None):
    root=root or wordnet_root()
    if root.resolve()==(CATEGORIES.parent/'wordnet').resolve():
        data=gzip.decompress((root/'roles.tsv.gz').read_bytes())
        if (root/'source.sha256').read_text().splitlines()!=[sha256(CATEGORIES.read_bytes()).hexdigest(),sha256(data).hexdigest()]:
            raise ValueError('Rebuild role projection from verified WordNet inputs')
        return MappingProxyType(dict(row.split('\t') for row in data.decode().splitlines()))
    def verified(name,digest):
        path=root/name
        data=path.read_bytes() if path.is_file() else gzip.decompress((root/(name+'.gz')).read_bytes())
        if sha256(data).hexdigest()!=digest:raise ValueError('Unexpected WordNet file '+name)
        return data.decode('utf8').splitlines()
    entries=parse(CATEGORIES.read_text())
    mapping={w.get('name'):w.get('content') for w in entries
             if w.type=='vm.entry' and w.get('category')=='talk-lexname'}
    if len(entries)!=len(mapping) or not mapping:raise ValueError('Invalid WordNet mapping')
    names=verified('lexnames','4767e2a1c6e68c1a93aa6b7c4ef7ebe9a815b50d7d5aac2788696f2cf3633bf1')
    labels={f[0]:mapping[f[1]] for f in map(str.split,names) if f[1] in mapping}
    return consensus(verified('data.noun','2cad22fe43461ee7ae61a564ae6a518c57445c8597e53542caddb5c26a6a5d94'),labels)
