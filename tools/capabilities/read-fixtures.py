"""Recreate the small, reviewable reader fixtures for negative and boundary tests."""
from wirevm.reading import read,reader_name
from pathlib import Path
import json

path=Path('tests/js/capability-readings.json')
words=json.loads(path.read_text())
if reader_name()!='rvss':raise ValueError('Fixture requires the rVSS reader')
sentences=read(list(words),jobs=4)
if not all(sentences):raise ValueError('Invalid fixture reading')
path.write_text(json.dumps(dict(zip(words,sentences,strict=True)),ensure_ascii=False,indent=2)+'\n')
