"""Generate user language only. No chosen action, assistant plan or reward is asked of Qwen."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,time
from client_words import request

DIR=Path(os.environ['NX'])
PROPOSALS=DIR/'proposals'
TARGETS={
'group': 'Group XNAME and YNAME under the new group name ZNAME.',
'add':'Add a diagram node named XNAME.',
'rename':'Rename XNAME to YNAME.',
'colour':'Make XNAME COLOUR.',
'large':'Make XNAME larger.',
'from':'Start a new arrow from the COLOUR node. Leave its destination unspecified.',
'to':'Draw a new arrow into the COLOUR node. Leave its source unspecified.',
'forward':'Draw an arrow from the COLOUR node to XNAME.',
'back':'Draw an arrow from XNAME to the COLOUR node.',
'correct':'Change the existing arrow to point to XNAME instead.',
'label':'Label that arrow XNAME.',
'answer_from':'The source is XNAME.',
'answer_to':'The destination is XNAME.',
'which':'I mean XNAME.',
'direct':'Connect XNAME to YNAME with an arrow.',
'social':'The drawing looks great. (only a comment of approval)',
'outside':'Export this diagram as a PDF.'}
STYLES=['an informal short imperative, use different verbs',
        'a polite question addressed to the designer, vary the verb',
        'a brief request with an unrelated closing comment in a separate sentence',
        'a request with a personal introduction, use personal pronouns',
        'telegraphic language with the object first, change word order',
        'an indirect request with a modal verb, use varied synonyms',
        'two sentences, a short side comment followed by a precise direct request',
        'a simple request with varied terms, mention the diagram or canvas']
COUNT=12


def generate(item):
    key,style=item
    filename=PROPOSALS/f'{key}-{style}.json'
    if filename.exists():
        return
    goal=TARGETS[key]
    prompt=(f'Write {COUNT} different short English user messages in a diagram editor. '
        'Each message must express the same single goal, no assistant messages or tool names. '
        'Keep exactly the literal placeholders in the goal, spelled exactly XNAME, YNAME, ZNAME or COLOUR. '
        'Keep each once. Do not invent names, colours, extra tasks, directions or details. '
        'For unspecified arrow endpoints simply omit them. Do not say they are missing. '
        'For answers to questions, just answer. Do not invent an instruction. For a comment, no command. '
        'Under 19 words per item. Output a JSON array of strings. '
        f'Writing style: {STYLES[style]}. Goal: {goal}')
    data=dict(model='qwen4-35b-a3b',temperature=.84,seed=731+style,max_tokens=550,
        messages=[dict(role='user',content=prompt)],chat_template_kwargs=dict(enable_thinking=False),
        response_format={'type':'json_schema','json_schema':{'name':'client','strict':True,
             'schema':{'type':'array','items':{'type':'string'},'minItems':COUNT,'maxItems':COUNT}}})
    raw=request(data)
    filename.write_text(raw)


if __name__=='__main__':
    PROPOSALS.mkdir(exist_ok=True)
    start=time.monotonic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i,_ in enumerate(pool.map(generate,[(k,j) for j in range(len(STYLES)) for k in TARGETS]),1):
            if i%8==0:
                print(i,round(time.monotonic()-start,1),flush=True)
