"""Program-controlled customer. The model only sees opaque phrase markers."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import http.client
import json
import re
import sys
from time import perf_counter

from world import build, STORE, ORIGIN, DESTINATION, OUT, BACK, SERVICE

MODEL = 'qwen4-35b-a3b'
LEVELS = ('complete', 'missing')
MARKERS = {ORIGIN:'FROM', DESTINATION:'TO', OUT:'LEAVE', BACK:'RETURN'}
CUES = {ORIGIN:'from', DESTINATION:'to', OUT:'departing on', BACK:'returning on'}
GLOSS = dict(TRIP='a noun phrase for the flight', FROM='from a city', TO='to a city',
             LEAVE='departing on a date', RETURN='returning on a date',
             INFO='the airline and price')
SYSTEM = """Write a brief natural English customer request with the given placeholders.
Use each supplied bracketed symbol exactly once, preserving brackets. Each stands for a
complete phrase including its prepositions. Never write out any details or repeat their
meaning. Ask explicitly for [INFO]. Only give the customer's words. No extra wishes,
conditions, facts, negation or alternatives. One or two short sentences."""
STYLES = ('conversational', 'very concise', 'formal', 'friendly', 'direct', 'casual',
          'polite', 'in a hurry')
FORBIDDEN = re.compile(r"\d|n't|\b(no|not|never|except|instead|or|avoid|only|cheap\w*|best|earl\w*|late\w*|fast\w*|direct|nonstop|economy|business|first|class|prefer\w*|morning|night|afternoon|tomorrow|today|next|tickets?|passengers?|stops?|connection\w*|via|transfer\w*|layover\w*|arriv\w*|book\w*|reserv\w*|from|depart\w*|return\w*|round\w*|one|two)\b", re.I)


def spoken(value):
    return date.fromisoformat(value).strftime('%B %-d') if re.fullmatch(r'2019-\d\d-\d\d', value) else value


def visible(goal, level):
    return {k:v for k,v in goal[3].items() if level == 'complete' or k not in goal[4]}


def phrases(goal, level):
    trip = 'a round-trip flight' if BACK in goal[3] else 'a one-way flight'
    return {'TRIP':trip, **{MARKERS[k]:f'{CUES[k]} {spoken(v)}'
                             for k,v in visible(goal,level).items()}, 'INFO':'the airline and price'}


def render(form, substitutions):
    for key, phrase in substitutions.items():
        form = form.replace('['+key+']', phrase)
    return form[0].upper()+form[1:]


def rejection(form, substitutions):
    symbols = re.findall(r'\[([A-Z]+)\]', form)
    if sorted(symbols) != sorted(substitutions):
        return 'markers'
    residual = re.sub(r'\[[A-Z]+\]', ' ', form)
    if re.search(r"[^a-zA-Z .,!?'’-]", residual) or len(residual.split()) > 26:
        return 'format'
    if FORBIDDEN.search(residual) or re.search(r'\b(to|on|for the|a|the|at|in) +\[(?:TRIP|FROM|TO|LEAVE|RETURN|INFO)\]', form, re.I):
        return 'scope'
    if re.search(r'\]\w|\w\[|\]\[',form):
        return 'boundary'
    route = " ".join("["+k+"]" for k in substitutions if k != 'INFO')
    if route not in form:
        return 'scope'
    return ''


def retry_parts(parts):
    return {'ROUTE':' '.join(v for k,v in parts.items() if k!='INFO'), 'INFO':parts['INFO']}


def fallback(subs):
    route = ' '.join('['+k+']' for k in subs if k != 'INFO')
    return 'I need '+route+'. What are [INFO]?'


RETRY = """Write one short natural English request for information from a customer to an assistant.
Use the two tokens ROUTE and DETAILS exactly once each. They include their own articles.
ROUTE stands for a full noun phrase starting with a, including all travel details.
DETAILS stands for a full noun phrase starting with the, covering all the information requested.
Only use the tokens, no actual facts, reservations, wishes or constraints. No extra details."""


def request(job, retry=False):
    i, goal, level = job
    parts = phrases(goal,level)
    prompt = 'Style: '+STYLES[i%len(STYLES)]+'. Symbols to use: '+', '.join(
        '['+k+'] = '+GLOSS[k] for k in parts)
    if retry:
        prompt = 'Write in a '+STYLES[i%len(STYLES)]+' style. '+(
            'Start with the information request.' if i%3==0 else 'Use one sentence.' if i%3==1 else 'Use two sentences.')
    body = dict(model=MODEL, messages=[dict(role='system',content=RETRY if retry else SYSTEM),
                                       dict(role='user',content=prompt)],
                temperature=0.7, seed=(2379 if retry else 1379)+i, max_tokens=96, cache_prompt=False,
                chat_template_kwargs={'enable_thinking':False},
                response_format={'type':'json_schema','json_schema':{'name':'client','strict':True,
                    'schema':{'type':'object','properties':{'text':{'type':'string'}},
                              'required':['text'],'additionalProperties':False}}})
    path = STORE/f'{goal[0]}-{level}.json'
    if retry:
        first = json.loads(path.read_text())['form']
        if not rejection(first, parts):
            return
        path = path.with_suffix('.retry.json')
    if path.exists():
        assert json.loads(path.read_text())['input'] == body
        return
    client = http.client.HTTPConnection('127.0.0.1',8090,timeout=90)
    try:
        start = perf_counter()
        client.request('POST','/v1/chat/completions',json.dumps(body),{'Content-Type':'application/json'})
        response = client.getresponse()
        if response.status != 200:
            raise ValueError(response.status)
        raw = json.loads(response.read())
        assert raw['model']==MODEL
        choice = raw['choices'][0]
        form = json.loads(choice['message']['content'])['text'] if choice['finish_reason']=='stop' else ''
        path.write_text(json.dumps(dict(input=body, form=' '.join(form.split()),
                                        wall=perf_counter()-start, usage=raw['usage'])))
    finally:
        client.close()


def jobs(goals):
    for i, goal in enumerate(goals):
        for j, level in enumerate(LEVELS):
            yield i+len(goals)*j, goal, level


def respond(act, private):
    if act.service != SERVICE or not set(act.fields).intersection(private):
        return 'I have no preference.', {}
    revealed = {k:private[k] for k in act.fields if k in private}
    return ', '.join(spoken(v) for v in revealed.values())+'.', revealed


def clean_retry(text):
    return re.sub(r'\bDETAILS\b','[INFO]',re.sub(r'\bROUTE\b','[ROUTE]',text))


def wording(form, second, parts):
    reason = rejection(form,parts)
    if not reason and 'the airline and price' in form.casefold():
        reason = 'duplicate'
    if not reason:
        return form, render(form,parts), '', ''
    retry = clean_retry(second)
    issue = rejection(retry,retry_parts(parts))
    if not issue and re.search(r'\b(a|the|its|your) \[(ROUTE|INFO)\]|\] \[',retry,re.I):
        issue = 'grammar'
    if not issue:
        return retry, render(retry,retry_parts(parts)), reason, ''
    return fallback(parts), render(fallback(parts),parts), reason, issue


if __name__ == '__main__':
    start = perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        out = list(pool.map(lambda job: request(job, '--retry' in sys.argv), jobs(build()[1])))
    print('forms', len(out), 'wall', round(perf_counter()-start,2))
