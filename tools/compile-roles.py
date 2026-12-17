"""Make a deterministic, minimal projection from verified WordNet 3.1 source files."""
from pathlib import Path
import gzip
import sys
from wirevm.tools.role_types import CATEGORIES, from_wordnet
from hashlib import sha256

if __name__=='__main__':
    types=from_wordnet(Path(sys.argv[1]))
    data=''.join(word+'\t'+types[word]+'\n' for word in sorted(types))
    raw=data.encode()
    target=CATEGORIES.parent/'wordnet'
    (target/'roles.tsv.gz').write_bytes(gzip.compress(raw,mtime=0))
    (target/'source.sha256').write_text(sha256(CATEGORIES.read_bytes()).hexdigest()+'\n'+sha256(raw).hexdigest()+'\n')
    print(len(types),'unanimous noun categories')
