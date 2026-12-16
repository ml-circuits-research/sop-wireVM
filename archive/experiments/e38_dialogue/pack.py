"""Portable E38 checkpoint and the corresponding checked decodeNL realizations."""
import csv,io,zipfile,numpy as np
from pilot import cert,groups,base,root

with np.load(base/'step.npz',allow_pickle=True) as trained:
    model=io.BytesIO()
    np.savez_compressed(model,**{k:trained[k] if k!='names' else trained[k].astype(str) for k in trained.files})
buffer=io.StringIO(newline='')
writer=csv.writer(buffer,lineterminator='\n')
writer.writerow(('group','input','output','sop'))
for k,ts in list(groups.items())+[('value',[t for t in cert if not any(t in ts for ts in groups.values())])]:
    for t in ts:
        writer.writerow((k,t,cert[t]['output'],cert[t]['sop'].replace('\n',' ')))
with zipfile.ZipFile('models/dialogue-e38.zip','w') as archive:
    for k,data in [('step.npz',model.getvalue()),('certified.csv',buffer.getvalue().encode()),
                   ('validation.json',(root/'validation.json').read_bytes()),
                   ('lexicon.csv',open('worlds/dialogue/lexicon.csv','rb').read())]:
        archive.writestr(zipfile.ZipInfo(k),data,compress_type=zipfile.ZIP_DEFLATED)
