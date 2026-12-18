# Aceeași observație, ținte diferite

Am comparat toate cele 2.309.854 de decizii din antrenare și dezvoltare, cu meniul de 66 de operații și indicii despre tipul valorii.
Am găsit patru intrări cu ținte diferite, toate la primul apel din antrenare. Într-una se schimbă și memoria sesiunii.
Conflictele exacte sunt prea rare ca să explice singure erorile. Dificultatea de a folosi o informație prezentă rămâne o problemă separată.

## Ce am comparat

Am luat fiecare rând o dată, înainte de multiplicarea modulelor la antrenare. Fiecare decizie cuprinde starea publică, firele cererii, indiciile, apelurile anterioare și rezultatele acestora, în ordine, până la marcajul `choose` inclusiv. Starea este cea a traseului de referință. Am numărat și oprirea. Intrarea include cererea curentă. Acțiunile și argumentele de prezis sunt ascunse la alegere. Ținta este operația și tuplul ordonat de poziții, sau STOP.

- [Comparația exactă](exact.json) folosește secvențele de simboluri din dicționarul comun, care codifică fiecare clasă și toate tripletele. Catalogul de 175 de poziții și tabelul claselor sunt fixe. Două secvențe identice au prin construcție aceeași mască pentru fiecare operație și rol. Am verificat separat toate cele 3.399.302 referințe țintă. Toate erau disponibile înainte de poziția deciziei și admise de tip. Numărul și conținutul apelurilor anterioare coincid în fiecare grup de prefixe identice.
- [Verificarea după codare](shape.json) compară la aceeași poziție vectorul bipolar însumat pe 1.024 de componente, indicii tabelei învățate cu numărul fiecărei apariții, măștile claselor și, unde se aplică, muchiile cu rol și destinație. Un filtru ieftin elimină perechile sigur diferite, iar cazurile rămase se verifică integral cu funcția din browser. Comparația privește informația disponibilă înainte de proiecțiile învățate. Nu detectează confuzii apărute ulterior în ponderi, în rezumatul toolVSS sau prin rotunjire numerică.
- Cele 871.051 de rânduri de antrenare dau 2.255.362 de decizii. Cele 20.604 rânduri de dezvoltare dau 54.492. Nu folosim testul, panoul de confirmare sau conversațiile proprietarului.

Dintre cele 2.816.380 de simboluri, 1.492 au un echivalent la aceeași poziție după însumare. Toate aceste cazuri au aceleași triplete, în altă ordine. De exemplu, înregistrarea și executorul pot enumera diferit argumentele `choice` și `source`. Repetarea numărătorii cu simbolurile echivalente reunite lasă **aceleași nouă decizii în conflict**, în toate cele trei variante de adresare. Numărul de prefixe distincte scade de la 2.290.853 la 2.290.586.

**Niciunul dintre cele 20.604 de începuturi de cerere și niciunul dintre cele 54.492 de prefixe de dezvoltare nu apar identic în antrenare** cu starea inclusă, nici după această reunire. Asta lasă deschisă posibilitatea ca modelele să memoreze părți de probleme.

## Ce se întâmplă dacă schimbăm programele între ele

[Reluarea prin executor](effects.json) verifică octeții tuturor firelor codate, pozițiile țintă, răspunsul și lumea salvată. Apoi execută pe **aceeași stare inițială** programul celuilalt rând, prin pozițiile alese în reprezentarea de model. Se încearcă fiecare pereche ordonată cu ținte distincte.

| Intrări de antrenare | Ținte | Efectul inversării |
|---|---|---|
| „My name is Sam.” de două ori și „My name is Sam!” o dată | `frame-set` cu numele sau `speech.meet` | În patru inversări se schimbă și memoria. Numai primul program salvează numele. |
| „Can we keep going?” | `speech.start` sau `speech.listen` | Starea salvată coincide. Replica diferă. |
| „Honestly, I am not ready to go.” | `speech.start` sau `speech.listen` | Starea salvată coincide. Replica diferă. |
| „What do you know?” | `speech.start` sau `speech.self-abilities` | Starea salvată coincide. Replica diferă. |

Toate zece inversările sunt executabile. Șase păstrează exact lumea salvată. În toate zece se schimbă răspunsul și ambele note automate resping înlocuirea, fiindcă o alegere diferită în catalog primește alt identificator. Nu rezultă că fiecare alternativă este inadecvată conversațional. În cele nouă rânduri afectate ar rămâne patru etichete diferite față de alegerea majoritară a fiecărui grup. Acest număr descrie copierea programului în datele observate. Nu dă un plafon de succes în conversații autonome.

## Cât de des reapare în dezvoltare o structură din antrenare

Pentru prima decizie am făcut încă două comparații. În prima înlocuim fiecare valoare literală distinctă cu numărul primei sale apariții în cerere și stare. Dacă o valoare apare de două ori, primește același număr. În a doua eliminăm inclusiv această condiție. Păstrăm tipurile, ordinea, rolurile, pozițiile referințelor, legăturile către catalog și măștile. Înlocuirea afectează toate valorile literale, inclusiv numere și cuvinte. Asemănarea structurală poate deci grupa intenții sau fapte diferite.

| Dezvoltare | Cereri | Structură cu repetițiile păstrate | Structură fără valori |
|---|---:|---:|---:|
| Desen | 11.506 | 4.713 (41,0%) | 7.322 (63,6%) |
| Dialog cu stare | 6.097 | 4.906 (80,5%) | 5.534 (90,8%) |
| Replici din catalog | 2.100 | 93 (4,4%) | 338 (16,1%) |
| Suplimente | 901 | 776 (86,1%) | 779 (86,5%) |
| Total | 20.604 | 10.488 (50,9%) | 13.973 (67,8%) |

Separat, [4.284 de cereri](../references/results/typed-wireVSS-development.json) au același text brut ca în antrenare. O formulare identică poate apărea cu o altă stare.

[Scorurile autonome publicate, grupate după prima definiție structurală](strata.json), provin din aceleași două jurnale ca auditul efectului. Gruparea folosește starea de referință, iar modelul a răspuns pe starea proprie. Familiile, lungimile sesiunilor și greșelile anterioare pot diferi între grupuri.

| Model | Domeniu | Structură întâlnită la antrenare | Alte structuri |
|---|---|---:|---:|
| toolVSS | Dialog cu stare | 2.161/4.906 (44,0%) | 773/1.191 (64,9%) |
| wireVSS | Dialog cu stare | 2.390/4.906 (48,7%) | 941/1.191 (79,0%) |
| toolVSS | Desen | 3.194/4.713 (67,8%) | 4.179/6.793 (61,5%) |
| wireVSS | Desen | 3.889/4.713 (82,5%) | 5.693/6.793 (83,8%) |

Reapariția structurii nu garantează rezolvarea. Comparația este descriptivă și nu izolează efectul noutății.

## Reluare locală

Din rădăcina proiectului cu artefactele verificate `compare/typed`, `compare/continued/verification/compare`, `references-round/bank` și cele două jurnale `*-own.jsonl` de dezvoltare. Fișierele temporare se scriu în `$R/observations`. În repo se păstrează doar codul și rezultatele agregate. Nu sunt necesare GPU, API sau inferență nouă.

```bash
source experiments/diagram_dialogue/env.sh
export R="$(realpath "$DR")/references-round" WIREVM_READER=rvss
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
nice -n 15 python -B experiments/observation-audit/audit.py
nice -n 15 node experiments/observation-audit/replay.mjs
nice -n 15 python -B experiments/observation-audit/shape.py
nice -n 15 python -B experiments/observation-audit/strata.py
```
