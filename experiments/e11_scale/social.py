"""Collect free small talk with no expected phrasing and only the chatbot's own dialogue history."""
import csv
import json
from pathlib import Path
import argparse
from wirevm.converse import Chat,read_turns

root=Path(__file__).parent


def run(model,cases,inputs):
    bot=Chat(model)
    rows=[]
    for case,user in zip(cases,inputs,strict=True):
        if case['turn']=='1':bot.reset()
        out=bot.respond(user)
        rows.append(dict(**case,reply=out['text'],status=out['status'],input=user['circuits'],
                         output=out['circuits'],realized=out['sentences'],wires=out['wires'],drift=out['drift']))
    return dict(wave=bot.epoch,replies=rows)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('models',type=Path)
    ap.add_argument('runs',nargs='+')
    args=ap.parse_args()
    with (root/'social.csv').open() as f:
        cases=list(csv.DictReader(f))
    turns=read_turns([r['user'] for r in cases])
    for name in args.runs:
        folder=args.models
        if name in ['matched-10','pure-10']:folder=folder/'control'
        bundle='chat-'+name.replace('wave-','vsa-').replace('pure-','vsa-')+'.zip'
        data=run(folder/bundle,cases,turns)
        (root/name/'social.json').write_text(json.dumps(data,indent=2)+'\n')
        print(name,flush=True)
