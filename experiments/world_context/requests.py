"""Prepare both splits with independent IDs in the frozen multipart module."""
import json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'multipart'))
from preflight import groups
from generate import digest, checked

folder=Path('../sop-llm-dataset/dataset/assistant/editor-multipart-v1')
edition=json.loads((folder/'edition.json').read_bytes())
checked(edition['manifest_sha256']==digest((folder/'manifest.csv').read_bytes()),'Manifest changed')
for split in ('train','dev'):
    text=json.dumps(list(groups(folder,edition,split)))
    path=Path(os.environ['WORKDIR'])/('multi-'+split+'.json')
    if path.exists():checked(json.loads(path.read_text())==json.loads(text),'Wrong multipart input')
    else:path.write_text(text)
