"""Independent local text-only comparison. Only public assistant requests reach llama.cpp."""
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
import http.client
import json

from client import MODEL
from trial import prepare, run, ask_text
from world import STORE, digest
from wirevm.tools.intervention import Act

CACHE = STORE/'reference'
SYSTEM = """Resolve the user's request through a public service. Return ONE JSON action.
Pick the numbered method id from the menu. To ask a question put the missing field name(s)
in ask and leave args empty. To call the service leave ask empty and put each required
field and value in args as a string like slot_name=value. Include optional fields only if
the person specified a preference. Use canonical English city names and YYYY-MM-DD dates.
The current date is March 1, 2019. Use previous answers. Do not guess missing information.
You have at most four questions and one read. Results are shown automatically. No writes.
Use id 0 to stop. Menu lists required fields followed by optional fields after |.
"""
OBJECT = {'type':'object','properties':{
    'id':{'type':'integer'}, 'ask':{'type':'array','items':{'type':'string'}},
    'args':{'type':'array','items':{'type':'string'}}},
    'additionalProperties':False, 'required':['id','ask','args']}


def catalog(schema):
    methods = [(s['service_name'],m) for s in schema for m in s['intents']]
    prompt = SYSTEM+'\n'.join(
        f"{i} {s}.{m['name']} {'write' if m['is_transactional'] else 'read'} "+
        ' '.join(m['required_slots'])+' | '+' '.join(m['optional_slots'])
        for i,(s,m) in enumerate(methods,1))
    return methods,prompt


def body(prompt, texts, own):
    messages = [dict(role='system',content=prompt)]
    for j,t in enumerate(texts):
        if j:
            messages.append(dict(role='assistant',content=ask_text(own[j-1])))
        messages.append(dict(role='user',content=t))
    return dict(model=MODEL,messages=messages,temperature=0,seed=731,max_tokens=156,
                cache_prompt=True,chat_template_kwargs={'enable_thinking':False},
                response_format={'type':'json_schema','json_schema':{
                    'name':'action','strict':True,'schema':OBJECT}})


def call(payload, key):
    path = CACHE/(key+'.json')
    if not path.exists():
        client = http.client.HTTPConnection('127.0.0.1',8090,timeout=180)
        try:
            client.request('POST','/v1/chat/completions',json.dumps(payload),{'Content-Type':'application/json'})
            response = client.getresponse()
            if response.status!=200:
                raise ValueError(response.status)
            value = json.loads(response.read())
            assert value['model']==MODEL
            answer = value['choices'][0]
            item = dict(content=answer['message']['content'], status=answer['finish_reason'])
            path.write_text(json.dumps(item))
        finally:
            client.close()
    return json.loads(path.read_text())


def decode(methods, item):
    if item['status']!='stop':
        raise ValueError('cut')
    answer = json.loads(item['content'])
    i = answer['id']
    if i==0:
        return None,None
    if not 1<=i<=len(methods):
        raise ValueError('method')
    service, method = methods[i-1]
    fields = set(method['required_slots']).union(method['optional_slots'])
    if answer['ask']:
        if answer['args'] or not set(answer['ask']) <= fields:
            raise ValueError('question')
        return None,Act.ask(service,answer['ask'])
    args = dict(x.split('=',1) for x in answer['args'])
    if len(args)!=len(answer['args']) or not args.keys()<=fields:
        raise ValueError('arguments')
    return ((service,method['name']),args),None


def assistant(schema, answers=None):
    methods,prompt = catalog(schema)
    def choose(texts,own):
        payload = body(prompt,texts,own)
        key = digest(payload)
        item = call(payload,key) if answers is None else answers[key]
        try:
            return decode(methods,item)
        except (TypeError,KeyError,ValueError):
            return (('','malformed'),{}),None
    return choose


if __name__=='__main__':
    CACHE.mkdir(exist_ok=True)
    world,cases,schema,_ = prepare()
    choose = assistant(schema)
    start = perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i,_ in enumerate(pool.map(lambda c:run(c,world,choose),cases),1):
            if i%32==0:
                print('completed',i,'seconds',round(perf_counter()-start,2),flush=True)
