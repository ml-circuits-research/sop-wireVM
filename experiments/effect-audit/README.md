# Ce răspuns a primit utilizatorul și ce rămâne în sesiune

Am verificat cele două modele publicate cu 66 de operații și indicii, folosind cele 20.604 de cereri de dezvoltare și panoul existent de 240 de dialoguri.
Evaluatorul vechi poate acorda credit unei replici afișate greșit. Niciunul dintre cele două modele nu a încercat să mai apeleze ceva după un raport în jurnalele de dezvoltare.
Păstrăm scorurile publicate. Evaluatorul separat verifică dovada ultimului răspuns livrat și raportează distinct diferențele care pot afecta cererea următoare.

## Ce înseamnă zero dialoguri perfecte din 240

La wireVSS, 98 de sesiuni au trecut primele șase cereri. Desenarea săgeții a eliminat 93 dintre acestea și ștergerea nodului pe ultimele cinci. La toolVSS, toate cele 18 sesiuni încă perfecte după șase cereri au picat la săgeată. **Nicio sesiune nu a ajuns fără erori la prima întrebare de reamintire**, care apare la cererea nouă.

Am păstrat criteriul exact al funcției [paired](../compare/scoring.mjs). La fiecare pas se cere desenul complet corect, răspuns nevid, fără eroare sau clarificare de desen în așteptare, apoi se aplică verificările specifice pasului. O cerere poate trece după ce una anterioară a picat. Prima ratare se numără o singură dată pe dialog. Datele complete sunt în [toolVSS](paired-toolVSS.json) și [wireVSS](paired-wireVSS.json).

| Cerere | toolVSS trec din 240 | Prima ratare | Încă perfecte | wireVSS trec din 240 | Prima ratare | Încă perfecte |
|---|---:|---:|---:|---:|---:|---:|
| 1. Selectare | 134 | 106 | 134 | 201 | 39 | 201 |
| 2. Numele omului | 49 | 85 | 49 | 112 | 89 | 112 |
| 3. Numele asistentului | 41 | 31 | 18 | 134 | 14 | 98 |
| 4. Culoare | 90 | 0 | 18 | 150 | 0 | 98 |
| 5. Undo | 174 | 0 | 18 | 182 | 0 | 98 |
| 6. Redo | 90 | 0 | 18 | 149 | 0 | 98 |
| 7. Săgeată | 4 | 18 | 0 | 12 | 93 | 5 |
| 8. Ștergere | 0 | 0 | 0 | 2 | 5 | 0 |
| 9. Reamintirea numelui omului | 0 | 0 | 0 | 0 | 0 | 0 |
| 10. Undo | 4 | 0 | 0 | 12 | 0 | 0 |
| 11. Redo | 0 | 0 | 0 | 2 | 0 | 0 |
| 12. Reamintirea numelui asistentului | 0 | 0 | 0 | 2 | 0 | 0 |

Am verificat separat replica de la pașii 9 și 12, pe starea proprie a fiecărui model. Ignorăm aici greșelile de desen. Numele exact se compară după normalizarea literelor și a punctuației din proba originală. În toate aceste cazuri, ultima replică trimite la un rezultat cunoscut pentru câmpul nume al persoanei corecte. Niciun alt răspuns nu avea această dovadă sau măcar numele întreg printre cuvinte.

| Model | Nume cerut | Exact cu dovadă din 240 | Dintre care ratate de proba comună | Altă formulare cu dovadă |
|---|---|---:|---:|---:|
| toolVSS | Om | 92 (38,3%) | 92 | 0 |
| toolVSS | Asistent | 116 (48,3%) | 116 | 0 |
| wireVSS | Om | 134 (55,8%) | 134 | 0 |
| wireVSS | Asistent | 204 (85,0%) | 202 | 0 |

## Ce verifică evaluatorul separat

[Controalele](score.test.mjs) folosesc executorul comun și citiri soplang-nlu păstrate în repo. Ele forțează anumite apeluri pentru a testa măsurarea. Nu sunt predicții ale modelelor.

- Două citiri de nume returnează Ion pentru utilizator și Mara pentru asistent. Referința raportează Ion. Dacă după acest raport mai raportăm Mara, utilizatorul vede doar „Mara.”. Ambele note vechi acceptă rezultatul. La fel se întâmplă dacă după „Ion.” vine inventarul desenului sau o replică de rămas-bun.
- La invers, un raport greșit înlocuit de cel corect înainte de afișare poate fi creditat. Lumea comisă trebuie în continuare să treacă verificarea. Toate apelurile rămân în jurnal.
- [scoreV2](score.mjs) păstrează ambele note originale. Pentru notele suplimentare identifică ultimul rezultat care a produs textul livrat, urmează legătura `by` la apel și verifică tipul actului și dovada. Un raport se leagă de `dialog.finding` prin argumentul `finding`. Un răspuns din bibliotecă păstrează verificarea surselor citate. Operațiile automate de randare nu înlocuiesc dovada răspunsului.
- La salvare și redeschidere, aceeași valoare poate proveni din momente diferite. În alt control, două persoane pomenite la același pas produc o cerere de clarificare pentru „their”, în timp ce o singură mențiune recentă identifică persoana. Un al treilea control pornește de la două desene goale identice. Undo readuce obiecte cu nume diferite.

Diferențele de jurnal, mențiuni și istoric sunt semnalate separat. Comparația este structurală și păstrează identificatorii locali și ordinea. O diferență semnalează o posibilă divergență viitoare. Nu modifică scorul cererii curente.

## Efect asupra rezultatelor de dezvoltare

[Jurnalele reluate](dev.json) confirmă toate cele 41.208 verdicte originale stricte și toate cele 41.208 după conținut. Notele suplimentare coincid cu cele originale la fiecare cerere. Pe acest set, niciun plan înregistrat nu conține două rapoarte sau un apel suplimentar după un raport, o replică socială ori un răspuns din bibliotecă. Riscul demonstrat de controale rămâne relevant pentru strategii care produc programe mai lungi.

| Model | Reușite din 20.604, ambele note și ambele versiuni | Cereri cu raport | Reușite cu altă continuare posibilă | Alte mențiuni | Alt ultim mesaj de editare | Alt număr de pas |
|---|---:|---:|---:|---:|---:|---:|
| toolVSS | 12.245 (59,4%) | 2.752 | 14 | 8 | 6 | 5 |
| wireVSS | 15.154 (73,5%) | 2.760 | 14 | 11 | 3 | 4 |

Diferențele se pot suprapune. Dintre cererile reușite, niciuna nu a schimbat jurnalul afirmațiilor, rolurile sau stivele Undo și Redo față de referință. Cele 14 diferențe de continuare de la fiecare model pot include erori propagate de la cereri anterioare. Nu am evaluat dacă o cerere ulterioară ar fi afectată în fiecare dintre aceste cazuri.

## Reluare

Din rădăcina repo-ului, cu dependențele comparației și biblioteca SQLite construite. Variabila `R` indică directorul jurnalelor externe de dezvoltare create prin `experiments/references/report.py own`. Directorul său părinte conține `compare/paired.jsonl` și pachetul publicat în `compare/continued/verification/compare`.

```bash
source experiments/diagram_dialogue/env.sh
export WIREVM_READER=rvss R="$(realpath "$DR")/references-round"
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
set -o pipefail
node --test experiments/effect-audit/score.test.mjs
python -B experiments/effect-audit/dev.py | node experiments/effect-audit/dev.mjs
node experiments/effect-audit/paired.mjs toolVSS
node experiments/effect-audit/paired.mjs wireVSS
```

Pe dezvoltare, [dev.py](dev.py) furnizează strict grupurile `typed/dev`. [dev.mjs](dev.mjs) aliniază cererea, sesiunea, pasul și apelurile de referință, reexecută apelurile deja înregistrate cu stări separate și verifică textul și ambele verdicte originale pe fiecare rând. Două erori de selecție de argument la toolVSS au apărut înainte ca următorul apel să existe. Reluarea prefixului salvat trebuie să eșueze fără modificarea stării, iar fișierul de rezultate păstrează ambele mesaje de eroare. Pe panoul mixt, [paired.mjs](paired.mjs) folosește modelul publicat, înregistrează apelurile în memorie și le reexecută pentru a verifica separat răspunsurile despre nume. Amprentele panoului, modelelor și jurnalelor sunt în fișierele JSON.
