"""Local Qwen assistant. Only public arguments and observations reach the inference server."""
from concurrent.futures import ThreadPoolExecutor
import json, hashlib, os, time
from pathlib import Path
from client_words import request
from scenarios import WORK, frozen
from course import run

CACHE=WORK/'qwen'
SYSTEM="""You control a diagram editor. Choose one available action by zero-based number.
Only one edit per user request. Find a colour first if the object is described by colour.
To change the colour of a named object, set its colour. An arrow must have a source (from)
and a destination (to). If one is missing, ask for that field. If several objects match the
description, ask which. Never guess. You can inspect once and ask once, then edit.
Redirect changes the target of an existing arrow. Use the given object IDs. The diagram is
private except for the current list of objects and your own prior results. Use stop only
if the request cannot be handled. Return only the JSON object with your choice."""


def choose(frame,choices,system=SYSTEM):
    if len(choices)==1:
        return choices[0]
    public=dict(objects=[(o.id,o.kind,o.label,o.start,o.end,o.members) for o in frame.scene.objects],
                previous=frame.history,request=frame.messages[0][0],lookup=frame.found,
                asked=frame.question,reply=frame.messages[-1][0] if frame.question else '',
                choices=[str(i)+' '+c.key for i,c in enumerate(choices)])
    query=dict(model='qwen4-35b-a3b',temperature=0,seed=731,max_tokens=30,cache_prompt=True,
               chat_template_kwargs=dict(enable_thinking=False),
               messages=[dict(role='system',content=system),dict(role='user',content=json.dumps(public))],
               response_format={'type':'json_schema','json_schema':{'name':'edit','strict':True,'schema':{
                   'type':'object','properties':{'choice':{'type':'integer','enum':list(range(len(choices)))}},
                   'required':['choice'],'additionalProperties':False}}})
    key=hashlib.sha256(json.dumps(query,sort_keys=True).encode()).hexdigest()
    path=CACHE/(key+'.txt')
    if not path.exists():
        value=json.loads(request(query))['choice']
        assert type(value)==int and 0<=value<len(choices)
        tmp=path.with_suffix('.'+str(__import__('threading').get_ident()))
        tmp.write_text(str(value))
        tmp.replace(path)
    return choices[int(path.read_text())]


if __name__=='__main__':
    CACHE.mkdir(exist_ok=True)
    tasks,inputs=frozen('test')
    start=time.monotonic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=[]
        for i,row in enumerate(pool.map(lambda t:run(t,inputs,choose),tasks),1):
            rows.append(row)
            if i%8==0:
                print(i,round(time.monotonic()-start,1),'s',flush=True)
    (WORK/'reference.json').write_text(json.dumps(rows))
    print('reference',len(rows),sum(t['success'] for t in rows))
