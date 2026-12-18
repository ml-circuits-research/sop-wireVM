# labyrinthVSS · Starea prototipului la 15 decembrie 2026

Sesiunea toolVSS poate începe direct cu START-HERE.md. Modelul SODA este inclus. Nu repeta măsurătorile înainte de a citi artifacts/. Antrenarea comparativă completă pentru echo este pasul rămas.

## Arhitectura implementată

1. În wirevm/tools/labyrinth/state.py, project citește circuite SOP autentice. Păstrează vorbitorul, propoziția, ID-ul și calea până la fiecare valoare. O căutare pe graful referințelor leagă argumentele de clauze. Niciun modul nou nu fabrică sintaxă.
2. TransitionMiner din mining.py învață din perechi A–B și triple A–B–A′. Din prefix prezice clasa intervenției B. Din prefix și clasa B estimează reacția lui A′. Ultima intervenție lipsă rămâne necunoscută. Separat descoperă ce valori noi apar după întrebări cu prefix comun de două până la patru cuvinte. Păstrează familii cu cel puțin 20 de observații, cinci apariții ale efectului și frecvență relativă de cel puțin trei ori peste medie. Acestea sunt asocieri observaționale.
3. induce încearcă să reproducă B printr-o formulare recurentă sau o variabilă legată de o adresă relativă din ultimele șase intervenții. Fiecare traseu este reexecutat. Sunt necesare trei dialoguri distincte și, pentru variabile, două valori. Vocabularul permis și clasele observabile sunt proiectate manual. Prototipul învață tiparele, suportul și distribuțiile.
4. Policy.plan din policy.py combină frecvențe condiționate, un vector bipolar de 512 dimensiuni cu legare rol–valoare și compatibilitatea efectului anticipat cu distribuția observată în situații similare. Ponderile de combinare sunt euristice. target_effect și target_literal permit destinații explicite. O destinație lexicală nu certifică o intenție.
5. Executorul SOP local rulează select, opțional recall și bind, apoi verify, render și halt. Reface legăturile pe istoricul curent. LabyrinthChat returnează text, circuits, sentences, status, wires și drift prin open_chat. Cititorul recitește rezultatul înainte de commit. Această ramură nu oferă certificarea completă decodeNL a toolVSS.
6. În grounded.py, explorarea tuturor ramurilor legale produce acțiunile de cost minim. Apprenticeship învață frecvența optimalității în funcție de starea observată. O întrebare costă patru unități, celelalte acțiuni câte una. La fiecare rezultat se alege din nou. task.py permite atașarea unui obiectiv explicit și suspendă execuția până la alegerea reală. Simulatorul primește obiectivele de la aplicație.
7. effects_bridge.py păstrează proiecția toolVSS. În lipsa consensului, caută o partiționare printr-un câmp aprobat de aplicație. Cere alegerea, verifică versiunea sursei și reexecută întregul set prin ResultSession. Nicio valoare parțială nu este livrată. weak_labels.py este o contribuție separată pentru etichetarea offline.

## Rezultate înghețate

Pe SODA 0000–0002, numai train, 22.039 dialoguri au furnizat 139.472 perechi și 116.865 triple. Au rămas 322 operatori, 27 cu variabilă, toți cu sursă în mesajul curent. Două antrenări au produs același ZIP. Pe 0124, cu istoricul real, 399 din 56.850 de replici au fost exacte. Dintre cele 50.737 noi, 27 erau construibile și două au fost selectate. Fără scorul efectului au fost 409 potriviri, fără VSA 387. Scorul Brier pe 48.704 de reacții a scăzut de la 0,67447 folosind doar intervenția observată la 0,66120 cu istoric. Acuratețea primei clase a scăzut de la 44,33% la 43,42%. Un răspuns literal diferit poate fi acceptabil. Repetarea frecventă a acelorași fraze rămâne o problemă.

Simulatorul a învățat pe 15 lumi și 2.062 stări neterminale. La 16 apeluri, politica și cele trei controale rezolvă 96 de cazuri și justifică 48 de abțineri. Politica folosește 1.164 de apeluri și 72 de întrebări. La opt apeluri rezolvă 84/144, față de 92 pentru politica ce întreabă imediat. Rezultatele nu măsoară interpretarea liberă a limbajului.

## Reproducere opțională

Din sop-wireVM, după instalare, cu sop-llm-dataset alături și KIT definit ca în README.md, folosește un director extern nou.

```bash
D=../external-data/wirevm/labyrinth-run-01
mkdir -p "$D"
python -m experiments.labyrinth_vss.train --modules 0 1 2 --out "$D/model.zip"
python -m experiments.labyrinth_vss.evaluate --model "$D/model.zip" --modules 124 --out "$D/full.json" --events "$D/full.jsonl"
python -m experiments.labyrinth_vss.probes --model "$D/model.zip" --modules 124 --out "$D/probes.json"
python -m experiments.labyrinth_vss.grounded --budget 16 --out "$D/grounded.json"
source experiments/effects/env.sh
python -m experiments.e66_reactions.assemble_reactions
python -m experiments.labyrinth_vss.toolvss_demo --parent "$EFFECT_PARENT" --out "$D/joint.json"
```

Pentru comparații folosește --no-effects și --no-vsa separat, cu fișiere noi. Pentru etichetare rulează weak_pilot cu --split dev --folder /cale/sgd/dev --out rezultat.json și repetă pe test. Pentru antrenarea pereche urmează toolVSS-handoff.md. Nu folosi replica viitoare la inferență. Cazurile oficiale au fost deja examinate. Rezervă servicii și dialoguri noi pentru decizia de promovare.

## Ce rămâne

Prioritatea este validarea echo pe livrare verificată. Separat, investighează cele 154 de pierderi după recuperarea valorilor. Pentru labyrinthVSS, următoarea etapă este deducerea automată a mai multor obiective și legarea fiecăruia de surse, cu verificare după fiecare pas. Compară pe aceleași cazuri obiective furnizate și prezise, istoric complet și redus, rezultate revizuite și stabile. Măsoară cererea întreagă, răspunsurile nesolicitate, erorile și costul. Nu extinde antrenarea socială înainte de a demonstra că există trasee productive pentru răspunsuri noi.
