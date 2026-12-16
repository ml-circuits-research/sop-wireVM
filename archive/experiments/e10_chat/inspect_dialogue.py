"""Generate a self-contained, offline browser inspector from measured traces."""
from pathlib import Path
import argparse
import csv
import hashlib
from collections import Counter
import json

ap=argparse.ArgumentParser()
ap.add_argument('out',type=Path)
ap.add_argument('runs',nargs='+',type=Path)
args=ap.parse_args()
runs = {}
for folder in args.runs:
    for suite in ['site','dialogue','transfer','follow','short','opening']:
        trace = folder / ('stages.json' if suite=='dialogue' else suite+'-stages.json')
        if not trace.exists():
            continue
        data=json.loads(trace.read_text())
        diagnosis=folder/'diagnose.json'
        if diagnosis.exists():
            data['diagnosis']=json.loads(diagnosis.read_text())['results']
        review=folder/(suite+'-review.csv')
        if review.exists():
            with review.open() as src:
                for q, grade in zip(data['replies'],csv.DictReader(src),strict=True):
                    digest=hashlib.sha256((q['user']+'\n'+q['reply']).encode()).hexdigest()
                    if digest != grade['sha256'] or (q['session'],q['turn']) != (grade['session'],grade['turn']):
                        raise ValueError('stale evaluation '+str(review))
                    q['verdict']=grade['verdict']
            data['grades']=Counter(q['verdict'] for q in data['replies'])
        runs[folder.name+' / '+suite]=data
out="""<!DOCTYPE html>
<html lang="ro"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>wireVM · Inspecția dialogului</title>
<style>
*{box-sizing:border-box}body{margin:auto;background:#f4f5f2;color:#182e31;font:16px/1.48 system-ui;max-width:1300px;padding:24px}
h1,h2,h3{line-height:1.14}h1{letter-spacing:-1.5px;font-size:34px}h3{font-size:14px;text-transform:uppercase;letter-spacing:1.3px;color:#49666a}
header,article,aside{background:white;border:1px solid #dce4dd;border-radius:12px;padding:18px;margin:10px 0}
header{background:#12363b;color:#fff;padding:22px}select,button{font:inherit;color:inherit;background:white;border:1px solid #d1deda;padding:8px;border-radius:6px;cursor:pointer}select{color:#163a40}button{display:block;text-align:left;width:100%;margin:3px 0;border:0}
button.on{background:#def2e8;color:#006343}button:hover{background:#eef4ef}aside{max-height:78vh;overflow:auto;position:sticky;top:12px;align-self:start}
main{display:grid;grid-template-columns:26% 1fr;gap:14px}pre{background:#f3f6f5;padding:12px;border-radius:8px;white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.55 monospace}summary{cursor:pointer;font-weight:600}small{color:#567773}
.ok,.warn,.chip{display:inline-block;border-radius:5px;padding:4px 7px;margin:2px;background:#e3f6ee;color:#046047;font-size:14px}.warn{background:#fff0d7;color:#8a4018}.chip{background:#f1f4fb;color:#193661}
.response{background:#eaf6f1;border-left:3px solid #00836c;padding:14px;font-size:19px}#totals{display:flex;gap:20px;flex-wrap:wrap;margin-top:14px}#totals b{font-size:24px}#totals span{color:#d5e7e9}td,th{text-align:left;padding:7px;border-bottom:1px solid #dfebe7}
@media(max-width:730px){main{display:block}aside{position:static;max-height:200px}body{padding:10px}}
</style>
<header>wireVM &nbsp; / &nbsp; E10 · E11 &nbsp; / &nbsp; SOP Lang
<h1>Unde se pierde sensul?</h1>
<label>Experiment <select id="run"></select></label> <div id="totals"></div></header>
<article id="picks"></article><article id="reference"></article>
<main><aside id="nav"></aside><section id="detail"></section></main>
<script>
const runs=DATA_HERE;
const labels={useful:'utile',partial:'parțiale',wrong:'greșite',abstain:'abțineri'};
const el=id=>document.getElementById(id);
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const chip=(ok,yes,no)=>'<span class="'+(ok?'ok':'warn')+'">'+(ok?yes:no)+'</span>';
const tags=words=>words.map(t=>'<span class="chip">'+esc(t)+'</span>').join('');
let idx=0;
const picks=[
 ['wave-4 / short',7,'Liora → Rowan → Of course.'],
 ['smooth / site',24,'Pagina albă → colet deteriorat'],
 ['smooth / dialogue',29,'ZX834 → code'],
 ['meaning / transfer',29,'Schelet → podcast'],
 ['expanded1 / transfer',1,'Temperatura cuptorului → Paris'],
 ['meaning / transfer',20,'Lasagna → frază incoerentă'],
 ['smooth / transfer',4,'Energie → două abțineri'],
 ['smooth / dialogue',17,'Cadou → sugestie utilă'],
 ['smooth / dialogue',10,'Schimbarea destinației → Praga']
].filter(([k,i])=>runs[k] && runs[k].replies.length>=i);
function pick(i){el('run').value=picks[i][0];idx=picks[i][1]-1;draw()}
el('picks').innerHTML='<b>Exemple din rulări reale</b> &nbsp;'+picks.map((p,i)=>'<button class="chip" style="width:auto" onclick="pick('+i+')">'+esc(p[2])+'</button>').join('');

for(const k of Object.keys(runs))el('run').add(new Option(k,k));
function draw(){
 const run=runs[el('run').value], a=run.replies, q=a[idx], c=run.counts;
 el('totals').innerHTML=[[c.turns,'ture'],[c.wires,'fire'],[c.unbind_mismatch,'diferențe la decodarea VSA'],[c.native_valid+'/'+c.sentences,'propoziții valide'],[c.readback_match+'/'+c.sentences,'recitiri identice']].map(([n,t])=>'<span><b>'+n+'</b> '+t+'</span>').join('');
 el('reference').innerHTML='<b>Verifică întâi dacă răspunsul satisface cererea.</b> Un circuit valid poate fi irelevant. La o recitire diferită, compară firele și ordinea cuvintelor înainte de a atribui eroarea decodorului.';
 if(run.grades) {
   const grades=Object.entries(run.grades).map(([k,v])=>v+' '+labels[k]);
   el('reference').innerHTML='<b>Evaluarea sensului · '+grades.join(' · ')+'</b><p>Verdict dat la citirea dialogului. Punctuația și ordinea contează doar când afectează sensul sau cererea. Abținerile nu aduc puncte de utilitate.</p>'+el('reference').innerHTML;
 }
 if(run.diagnosis) {
   let table='<details><summary>Control cu circuitele de referință, separat de dialogul liber</summary><table><tr><th>Domeniu</th><th>Text exact</th><th>Ordine diferită</th><th>Spații sau punctuație</th></tr>';
   for(const [k,v] of Object.entries(run.diagnosis)){const r=v.on_reference_circuits;table+='<tr><td>'+esc(k)+'</td><td>'+r.exact+'/'+r.sentences+'</td><td>'+(r.order||0)+'</td><td>'+(r.spacing_or_punctuation||0)+'</td></tr>'}
   el('reference').innerHTML+=table+'</table></details>';
 }
 el('nav').innerHTML=a.map((r,i)=>'<button class="'+(i===idx?'on':'')+'" onclick="idx='+i+';draw()"><small>'+esc(r.session)+' · '+r.turn+'</small><br>'+esc(r.user)+'</button>').join('');
 let html='<article><small>'+esc(q.criterion)+'</small>';
 for(const prior of a.slice(0,idx).filter(r=>r.session===q.session)) html+='<p><small>'+esc(prior.user)+'</small><br>'+esc(prior.reply)+'</p>';
 html+='<h2>'+esc(q.user)+'</h2><div class="response">'+esc(q.reply||'∅')+'</div>';
 if(q.verdict)html+=chip(q.verdict==='useful','Util',({wrong:'Greșit',partial:'Parțial',abstain:'Abținere'})[q.verdict]);
 html+='</article><article><h3>A · Citire</h3><pre>'+esc(q.input.join('\\n\\n'))+'</pre></article>';
 html+='<article><h3>B · Predicție și decodare VSA</h3>'+chip(!q.drift,q.wires+' fire recuperate fără diferențe',q.drift+' diferențe')+chip(q.status==='complete','Răspuns încheiat',esc(q.status))+'<pre>'+esc(q.output.join('\\n\\n'))+'</pre></article>';
 html+='<article><h3>C · decodeNL</h3>';
 q.inspection.forEach((r,i)=>{html+='<p>Valorile în ordinea firelor</p>'+tags(r.literals)+'<p>Ordinea aleasă pentru text</p>'+tags(r.order.map(j=>r.literals[j]))+'<p class="response">'+esc(q.realized[i])+'</p>'+chip(r.native.valid,'Validare reușită','Validare eșuată')+chip(r.readback,'Recitire identică','Recitire diferită');if(r.reread_if_different)html+='<details><summary>Compară cu recitirea</summary><pre>'+esc(r.reread_if_different)+'</pre></details>'});
 el('detail').innerHTML=html+'</article>';
}
el('run').onchange=()=>{idx=0;draw()};if(picks.length)pick(0);else draw()
</script></html>"""
args.out.parent.mkdir(exist_ok=True,parents=True)
args.out.write_text(out.replace('DATA_HERE',json.dumps(runs,ensure_ascii=True).replace('<','\\u003c')))
