"""Prepare held-out English forms only. No labels or actions come from this process."""
from pathlib import Path
import http.client, json, os, re
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(os.environ['DR'])
EXAMPLES={
'group':'Put XNAME and YNAME in a group called ZNAME.',
'add':'Add a node named XNAME.',
'rename':'Rename XNAME to YNAME.',
'colour':'Make XNAME COLOUR.',
'large':'Make XNAME larger.',
'from':'Draw an arrow from the COLOUR node.',
'to':'Draw an arrow pointing to the COLOUR node.',
'forward':'Draw an arrow from the COLOUR node to XNAME.',
'back':'Draw an arrow from XNAME to the COLOUR node.',
'correct':'No, change the destination of that arrow to XNAME.',
'answer_to':'To XNAME.',
'answer_from':'From XNAME.',
'label':'Label the arrow XNAME.'}

def request(data):
    conn=http.client.HTTPConnection('127.0.0.1',8090,timeout=180)
    try:
        conn.request('POST','/v1/chat/completions',json.dumps(data),{'Content-Type':'application/json'})
        res=conn.getresponse()
        body=res.read()
        if res.status!=200: raise ValueError(body[:300])
        return json.loads(body)['choices'][0]['message']['content']
    finally:
        conn.close()


def render(k):
    template=EXAMPLES[k]
    prompt=('Paraphrase this single message from a person editing a diagram. Give three concise natural English variants. '
            'Return JSON array of strings. Preserve all literal placeholders XNAME, YNAME, ZNAME, COLOUR exactly as present. '
            'Preserve arrow direction and any missing endpoint. Add no other facts. No questions or answers from an assistant. '
            'A short fragment may stay a fragment. Message: '+template)
    data=dict(model='qwen4-35b-a3b',temperature=.65,seed=623,max_tokens=180,
              messages=[dict(role='user',content=prompt)],chat_template_kwargs=dict(enable_thinking=False),
              response_format={'type':'json_schema','json_schema':{'name':'client','strict':True,
                               'schema':{'type':'array','items':{'type':'string'},'minItems':3,'maxItems':3}}})
    path=ROOT/('words-'+k+'.json')
    if not path.exists():
        path.write_text(request(data))
    print(k,path.read_text(),flush=True)

if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(render,EXAMPLES))
