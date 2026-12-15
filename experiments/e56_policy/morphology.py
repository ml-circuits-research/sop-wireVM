"""Compile English verb forms from the same pinned WordNet 3.1 source as the noun graph."""
from wirevm.tools.event_key import wordnet
from wirevm.tools.dialogue import ROOT
import csv,io
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

def build():
    _,verbs,exc=wordnet()
    bases={v for v in verbs if v.isalpha()}
    forms={v:'present' for v in bases}
    for v in sorted(bases):
        past=v+('d' if v.endswith('e') else 'ed')
        if v.endswith('y') and v[-2:-1] not in 'aeiou':
            past=v[:-1]+'ied'
        forms.setdefault(past,'past')
        forms.setdefault(v+'s','present')
    for word,base in exc.items():
        if word.isalpha() and not word.endswith(('ing','s')) and word!=base:
            forms[word]='past' if word not in bases else 'unknown'
    entries=sorted(forms.items())
    packed=io.BytesIO()
    with ZipFile(packed,'w') as archive,ZipFile(ROOT/'worlds/dialogue/wordnet31-nouns.zip') as nouns:
        def add(name,raw):
            archive.writestr(ZipInfo(name),raw,compress_type=ZIP_DEFLATED)
        add('LICENSE',nouns.read('LICENSE'))
        add('SOURCE.txt',b'WordNet 3.1. Inflected verb forms derived from data.verb and verb.exc. See experiments/e56_policy/morphology.py.\n')
        for i in range(0,len(entries),999):
            buf=io.StringIO()
            w=csv.writer(buf,lineterminator='\n')
            w.writerow(['form','tense'])
            w.writerows(entries[i:i+999])
            add(f'verbs/{i//999:03}.csv',buf.getvalue().encode())
    return packed.getvalue()


if __name__=='__main__':
    (ROOT/'worlds/dialogue/english-verbs.zip').write_bytes(build())
