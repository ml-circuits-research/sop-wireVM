# Ce model alege cel mai bine următorul apel de tool?

**18 decembrie 2026 · sop-wireVM · 66 de operații**

**Opus** a rezolvat 102 din cele 106 cereri comune tuturor modelelor. **Terra** a rezolvat 98, la circa o doisprezecime din costul estimat al lui Opus. **Sol** a rezolvat cele mai multe cereri dintre modelele care au parcurs toate cele 149 de cereri. Terra a încheiat mai multe sesiuni fără nicio greșeală decât Sol.

Aș folosi Terra pentru generarea inițială de exemple și aș verifica rezultatele prin executor. Opus merită încercat pe cazurile pe care Terra le ratează. În pilotul de conversații libere, Terra a îndeplinit doar unul dintre cele cinci scopuri. **Încă nu avem dovada că vreunul dintre modele poate produce singur un set de conversații corecte.**

[Demo](https://ml-circuits-research.github.io/nlu-demo/) · [Setări](https://ml-circuits-research.github.io/nlu-demo/settings.html) · [Comparație](https://ml-circuits-research.github.io/nlu-demo/model-comparison/) · [Rezultate și amprente](experiments/api-diagnostic/results/paired-partial.json)

În **Settings → API settings** selectezi OpenAI sau Anthropic, apoi modelul și cheia proprie. Pentru Terra și Sol poți păstra aceeași cheie OpenAI. Selectează apoi strategia **apiLLM** și începe o discuție nouă. Cheia este păstrată în clar în browser. Cererea, starea publică și rezultatele toolurilor ajung la furnizor. Folosește o cheie cu buget limitat. În comparația de mai jos am apelat furnizorii pe server prin pworker.

## 1. Aceleași 106 cereri pentru toate cele opt modele

Am comparat 54 de sesiuni încheiate de toate modelele. Fiecare începe cu aceeași lume. După fiecare cerere, modelul continuă cu lumea pe care tocmai a modificat-o. O sesiune este integral corectă numai dacă fiecare cerere a trecut verificarea.

| Model | Cereri rezolvate | Desen din 44 | Dialog din 52 | Alte probe din 10 | Sesiuni integrale din 54 | Cost API estimat, USD |
|---|---:|---:|---:|---:|---:|---:|
| Claude Opus 5.5 | 102/106 (96,2%) | 43 | 50 | 9 | 51 | 7,17 |
| GPT-6.1 Terra | 98/106 (92,5%) | 41 | 49 | 8 | 47 | 0,60 |
| GPT-6.2 Sol | 92/106 (86,8%) | 42 | 42 | 8 | 44 | 1,27 |
| wireVSS | 67/106 (63,2%) | 38 | 21 | 8 | 38 | local |
| Claude Sonnet 5.5 | 51/106 (48,1%) | 37 | 13 | 1 | 32 | 6,61 |
| toolVSS | 46/106 (43,4%) | 27 | 13 | 6 | 33 | local |
| GPT-6 Luna | 25/106 (23,6%) | 23 | 1 | 1 | 23 | 0,06 |
| Claude Haiku 5.5 | 12/106 (11,3%) | 11 | 1 | 0 | 10 | 0,25 |

Cele zece probe suplimentare includ trei replici sociale, trei cazuri de identitate implicită, trei cereri din perechi de contrast și o căutare în biblioteca de cunoștințe. O singură căutare spune foarte puțin despre capacitatea de a lucra cu biblioteca.

**Limita principală a comparației** este că lipsesc cele șase sesiuni mai lungi pe care Sonnet nu le-a terminat. Ele conțin 30 de cereri de dialog și toate cele 13 cereri din modulul explicit de identitate. Intersecția de 106 s-a stabilit după rulare, din cauza disponibilității. Rezultatul de 96,2% pentru Opus nu este o estimare a fluenței conversației sau a performanței pe trafic real.

## 2. Cât a parcurs fiecare din cele 149 de cereri planificate

| Model | Cereri rezolvate / evaluate | Sesiuni integral corecte / evaluate | Cereri rămase | Cost API estimat, USD |
|---|---:|---:|---:|---:|
| Sol | 123/149 (82,6%) | 47/60 | 0 | 2,08 |
| Terra | 116/149 (77,9%) | 49/60 | 0 | 1,02 |
| wireVSS | 92/149 (61,7%) | 41/60 | 0 | local |
| toolVSS | 62/149 (41,6%) | 35/60 | 0 | local |
| Luna | 25/149 (16,8%) | 23/60 | 0 | 0,08 |
| Haiku | 12/149 (8,1%) | 10/60 | 0 | 0,39 |
| Opus, incomplet | 130/136 (95,6%) | 55/59 | 13 | 9,82 |
| Sonnet, incomplet | 51/106 (48,1%) | 32/54 | 43 | 6,61 |

Opus și Sonnet au atins separat bugetul local de 10 USD pe zi în pworker. În plafon intră și alte apeluri din aceeași zi. Am numărat numai sesiuni întregi și am exclus cererile neexecutate. Opus are deja 130 de reușite. Dacă ultima sesiune adaugă între 0 și 13, intervalul posibil pe tot panoul este **87,2–96,0%**. Acestea sunt limite aritmetice, fără extrapolare statistică.

Costul însumează utilizarea raportată pentru fiecare decizie, inclusiv opririle și reîncercările. Un răspuns citit din memoria locală este evaluat la costul apelului inițial. Factura poate fi mai mică pentru răspunsuri reutilizate. Pentru modelele locale nu am calculat consumul electric. [Metoda de contabilizare](experiments/api-diagnostic/store.mjs) și [raportul pe modele](experiments/api-diagnostic/results/paired-partial.json) permit verificarea sumelor.

### De ce Terra și Sol își schimbă locul

Pe 149 de cereri, ambele au reușit în 108 cazuri, numai Sol în 15, numai Terra în 8, iar ambele au ratat 18. Avantajul net de șapte cereri pentru Sol provine în mare parte din câteva sesiuni.

| Subset | Sol | Terra |
|---|---:|---:|
| Cele 106 cereri comune tuturor | 92 | 98 |
| Cinci sesiuni suplimentare de dialog, 30 de cereri | 25 | 17 |
| O singură sesiune de identitate, 13 cereri | 6 | 1 |
| Total | 123 | 116 |

Pe primele 54 de sesiuni, Terra conduce cu șase cereri. Pe următoarele cinci, Sol recuperează opt. Pe ultima mai câștigă cinci. O singură legare greșită a unei persoane poate schimba răspunsurile la mai multe întrebări consecutive. Cele 13 cereri despre identitate sunt o singură conversație, deci nu permit o concluzie generală despre identitate.

## 3. Ce primește modelul și ce verificăm

1. Am ales prin [algoritmul de eșantionare](experiments/api-diagnostic/sample.py) sesiuni întregi din cele 20.604 cereri de dezvoltare. [Manifestul](experiments/api-diagnostic/results/panel.json) fixează 60 de sesiuni, 47 de categorii și 33 de surse. Alegerea prin amprentă preferă sesiuni scurte care acoperă mai multe categorii. Corpusul de test și panoul de confirmare au rămas în afara selecției.
2. Am folosit aceeași ediție cu 66 de operații și observații despre tipul valorilor, inclusiv pentru toolVSS. Am încărcat modelele locale publicate și am verificat deciziile lor față de urmele complete de dezvoltare. Varianta toolVSS implicită din demo are altă setare pentru indicii. toolLLM este în pauză și nu are rezultat în această comparație.
3. toolVSS și wireVSS primesc firele publice de stare și analiza cererii curente din soplang-nlu. apiLLM primește [descrierea textuală](experiments/api/single.mjs) a stării, cererea, contractele, valorile disponibile și identificatorii permiși. În această probă niciunul nu primește transcrierea conversației anterioare. La rulare, modelele locale nu consultă un LLM.
4. Modelul alege un singur apel cu argumente sau STOP. [Executorul comun](experiments/api/engine.mjs) verifică apelul, îl execută și comunică rezultatul sau motivul refuzului. Modelul poate repara eroarea. Limita este de 12 încercări și o oprire finală. Cererea întreagă este o tranzacție. Dacă eșuează, lumea revine la starea de la începutul cererii. Textul vizibil este produs de tooluri.
5. [Evaluatorul](experiments/compare/scoring.mjs) execută separat programul de referință. Verifică starea rezultată, existența răspunsului și, după caz, dovada, alegerea din catalog sau textul exact. Acceptă programe diferite cu efectul cerut. O diferență veche de stare poate face să pice și o replică local corectă. Pentru toate cererile încheiate, [reluarea](experiments/api-diagnostic/rescore.mjs) a reprodus răspunsurile și efectele, iar verificarea suplimentară a dovezii finale nu a schimbat niciun verdict.
6. Pe server, cererile plătite au trecut prin pworker. Am repetat deciziile pe răspunsurile salvate, fără acces la rețea. Pentru fiecare apel am cerut aceeași amprentă a modelului, furnizorului și corpului cererii. Arhiva de lucru rămâne locală și separată de datele de antrenare.

### Exemple care explică rezultatele

- La „My truck's colour is brown”, Sonnet a încercat repetat să rezolve „truck” ca pronume. [Contractul](schemas/tools/references.sop) acceptă formal o valoare, iar [implementarea](browser/editor-dialogue.mjs) cere un pronume din inventar. Pe cele 106 cereri comune, Sonnet a întâlnit acest refuz în 36 de cereri, cumulând 355 de încercări respinse din acest motiv. Opus a legat obiectul de utilizator și i-a scris culoarea.
- La „Your supervisor is based in Chicago”, Sol a scris locul în câmpul `place`. Referința cere `city`. Răspunsul e plauzibil, dar o întrebare ulterioară despre oraș poate avea alt rezultat. wireVSS a răspuns cu textul așteptat, însă a înregistrat persoana ca activitate. Am păstrat verdictele originale.
- Opus a ratat întrebarea despre hrana ibisului, descrierea unui desen și două replici legate de o clarificare. La ultimele două a epuizat numărul de apeluri permis.

### Cât schimbă interfața

Am încercat și apelarea nativă a funcțiilor furnizorului pe același panou. Pe 149 de cereri, Haiku a obținut 82 cu funcții și 12 când a trebuit să scrie direct un fir SOP. Luna a obținut 39 și respectiv 25. Cu istoricul adăugat în varianta cu funcții, Haiku a ajuns la 80, iar Luna la 45. [Comparația cu istoric](experiments/api-diagnostic/results/comparison.json) și [formatele intermediare](experiments/api-diagnostic/results/single.json) sunt păstrate separat. Performanța slabă la scrierea unui fir SOP nu dovedește că modelul este slab la orice formă de alegere a unei funcții.

## 4. Poate un model să producă demonstrații pentru antrenare?

În [SimulatedConversation](experiments/simulated_conversation/) Haiku joacă un om cu un scop ascuns. Asistentul propune apeluri pe baza stării publice. Am folosit aceleași cinci obiective și aceleași mesaje inițiale. Omul simulat a adaptat apoi conversația. Am verificat desenul, faptele, corecțiile, reamintirea și sursele acolo unde scenariul le cere. Am păstrat doar sesiunile care au atins obiectivul și au trecut reluarea.

| Asistent | Scopuri atinse | Cereri încercate | Lungimea sesiunilor păstrate | USD per sesiune păstrată |
|---|---:|---:|---|---:|
| [Sol](https://github.com/ml-circuits-research/sop-llm-dataset/tree/82717b84/dataset/assistant/simulated-conversation-sol-v1) | 2/5 | 47 | 4 și 7 | 0,328 |
| [Terra](https://github.com/ml-circuits-research/sop-llm-dataset/tree/82717b84/dataset/assistant/simulated-conversation-terra-v1) | 1/5 | 57 | 12 | 0,371 |
| [Sonnet, instrucțiunea inițială](https://github.com/ml-circuits-research/sop-llm-dataset/tree/82717b84/dataset/assistant/simulated-conversation-v1) | 2/5 | 53 | 5 și 12 | 1,172 |

Toți au terminat desenul. Sol a trecut și proba de cunoștințe, iar Sonnet a trecut scenariul mixt. Niciunul nu a trecut scenariul despre persoane. Pilotul Sonnet a precedat precizarea despre răspunsul deja emis de un tool. Costul include toate încercările și ambele roluri. Opus nu a parcurs acest pilot.

Cititorul a produs o analiză pentru toate cele 157 de cereri. Aceasta nu dovedește că toate analizele sunt corecte. Chiar și cele cinci sesiuni reușite conțin șapte cereri respinse. Modulele includ stările SOP, sintaxa, apelurile, reparațiile și rezultatele fiecărui pas. **Nu au intrat în antrenare, dezvoltare sau test.**

## 5. Cum se reproduce comparația

Codul comparației este la [f57557d3](https://github.com/ml-circuits-research/sop-wireVM/tree/f57557d3/experiments/api-diagnostic). [Ghidul tehnic](experiments/api-diagnostic/README.md) descrie pregătirea modelelor, înregistrarea joburilor și diferențele între furnizori. Amprenta completă a selecției este `4afed1296d0dc9f8cd83fbd34a05f5a98b0069a889e1cf637108a516e0cb498a`. Pentru cele 106 cereri comune este `7bc43ea2c1d95e18f111269b899bb831868b2c399f69a2d11fe23ea8546912c2`.

Pe mașina cu urmele salvate, comenzile următoare refac verificarea fără apeluri plătite. O mașină nouă are nevoie de o rulare proprie prin pworker. Serviciile pot răspunde diferit la o rulare nouă.

```bash
source experiments/diagram_dialogue/env.sh
export WIREVM_READER=rvss PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
export R="$(realpath "$DR")/references-round"
D=experiments/api-diagnostic
python "$D/sample.py" compact
for model in sol terra opus sonnet luna haiku; do
  node "$D/dev.mjs" compact "$model" receipt --cached
done
node "$D/rescore.mjs" wireVSS-state toolVSS-state sol-receipt terra-receipt luna-receipt haiku-receipt
PARTIAL=1 node "$D/rescore.mjs" sonnet-receipt opus-receipt
python "$D/paired.py" --partial sonnet-receipt opus-receipt
```

În [fișierul de rezultate](experiments/api-diagnostic/results/paired-partial.json), `results` este calculat numai pe intersecție. `coverage` are numitorul fiecărui model și identificatorii sesiunilor lipsă. Când toate sesiunile sunt încheiate, refacem verificarea fără `PARTIAL` și rulăm `python "$D/paired.py"`. Raportul complet are alt nume, pentru a păstra această măsurătoare.

### Aceleași obiective, alt utilizator simulat

[Terra ca utilizator, Sol la tooluri](https://github.com/ml-circuits-research/sop-llm-dataset/tree/fe2ac1a7/dataset/assistant/simulated-conversation-human-terra-sol-v1) au dus la capăt 4/5 conversații (6, 6, 6 și 11 cereri). Cu Haiku în rolul omului, Sol dusese la capăt 2/5. Această probă cu cinci obiective testează producția de exemple. Nu stabilește un clasament general între modele. Generare cu `run.mjs --seed pilot --sessions 5 --limit 12 --protocol sop-result --human openai:openai-terra:gpt-6.1-terra --assistant openai:openai-sol:gpt-6.2-sol` la `3420aa58`, prin pworker, urmată de `export.mjs`. Costul estimat al schimburilor distincte pe sesiune a fost 0,522 USD în total, inclusiv eșecul. În cazul ratat, o corectură de culoare a eșuat, apoi botul a repetat culoarea veche.

### Aceleași 24 de cereri, trei modele la alegerea apelurilor

Am păstrat starea inițială, cele 66 de operații, cititorul și verificarea efectului. Fiecare model primește rezultatul apelului înaintea deciziei următoare. Sumele sunt estimări din consumul raportat prin pworker pentru toate cele 24 de cereri.

| Model și rezultate | Rezolvate | Cu refuz urmat de reparație | Tranzacții anulate | USD |
|---|---:|---:|---:|---:|
| [Terra](experiments/dialogue-capabilities/policy-results.json) | 14/24 · 58,3% | 8 | 4 | 0,145 |
| [Sol](experiments/dialogue-capabilities/sol-results.json) | 13/24 · 54,2% | 6 | 6 | 0,290 |
| [Opus](experiments/dialogue-capabilities/opus-results.json) | 15/24 · 62,5% | 11 | 4 | 2,049 |

Opus rezolvă în plus față de Terra cazul în care culoarea era deja cea cerută. Cele șapte cereri fără program de control validat au rămas nerezolvate de toate trei. Printre ele sunt răspunsurile cu mai multe informații, unde utilizatorul vede doar ultima. O diferență de o cerere pe acest lot ales pentru diagnostic spune puțin despre conversațiile libere.

Reluare pe mașina cu răspunsurile API salvate, în mediul descris mai sus.

```bash
C=experiments/dialogue-capabilities
node "$C/run.mjs" --root "$R/dialogue-capabilities" --replay
node "$C/run.mjs" --root "$R/dialogue-capabilities-sol" --assistant openai:openai-sol:gpt-6.2-sol --replay
node "$C/run.mjs" --root "$R/dialogue-capabilities-opus" --assistant anthropic:anthropic-opus:claude-opus-5-5 --replay
```
