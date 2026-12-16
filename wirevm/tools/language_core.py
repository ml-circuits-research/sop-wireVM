"""One source of hand-supplied English cues for operation grounding."""
import csv
from pathlib import Path

TABLE = Path(__file__).resolve().parents[2]/'worlds/dialogue/language-core.csv'
with TABLE.open(encoding='utf-8') as stream:
    ROWS = tuple(csv.DictReader(stream))


def inventory(*,exclude=(),scopes=None):
    data = {}
    for row in ROWS:
        k = row['group']
        data.setdefault(k,[])
        if k not in exclude and (scopes is None or row['scope'] in scopes):
            data[k].extend(row['terms'].split())
    return data


class Section:
    """Expose the exact bytes hashed in the original experiments from the one declaration."""
    def __init__(self,family,header):
        self.family = family
        self.header = header

    def read_bytes(self):
        groups = {r['group'] for r in ROWS if r['family']==self.family}
        return (self.header+'\n'+''.join(f"{k},{' '.join(v)}\n" for k,v in inventory().items()
                                         if k in groups)).encode()


ARGUMENT = Section('argument','group,terms')
ENTRY = Section('entry','role,phrases')
