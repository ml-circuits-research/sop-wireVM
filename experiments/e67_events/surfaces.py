"""Certify questions using rVSS, the bundled renderer and the independent schema validator."""
from collections import Counter
import csv,io,json,subprocess
from triples import ROOT,WORK
from wirevm import parse
from wirevm.tools import event_questions as eq
from wirevm.toolvss import ToolChat
from assemble_reactions import build


def run():
    with (WORK/'associations.csv').open() as f:
        questions=sorted({q for n,k,q in csv.reader(f)})
    bot=ToolChat(io.BytesIO(build('e63')))
    reader=bot.reader
    decoder=bot.surfaces.renderer()
    data=[]
    rows=[]
    counts=Counter()
    checks=[]
    for q,g in zip(questions,reader.read(questions,jobs=8),strict=True):
        counts['candidates']+=1
        if not g or not (form:=eq.question(q,parse(g))):
            counts['invalid_graph']+=1
            continue
        text=decoder.decode(g)[0]
        if text!=q or reader.read([text])[0]!=g:
            counts['changed']+=1
            continue
        data.append([q,form,g])
        rows.append([q,form['gap'],int(form['addresses']),' '.join(form['need']),g.replace('\n',' ')])
        checks.append(json.dumps(['out',q,g])+'\n')
        counts['accepted']+=1
    native=subprocess.run(['node','experiments/e9_text/validate.mjs'],input=''.join(checks),text=True,capture_output=True,check=True)
    (ROOT/'surfaces.json').write_text(json.dumps(dict(readings=counts,validation=json.loads(native.stdout)),indent=2)+'\n')
    (WORK/'surfaces.json').write_text(json.dumps(data)+'\n')
    with (ROOT/'forms.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['question','gap','addressee','needs','rvss'])
        w.writerows(rows)
    print(counts,native.stdout[:225])


if __name__=='__main__':
    run()
