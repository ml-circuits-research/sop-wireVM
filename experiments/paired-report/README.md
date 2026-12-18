# Două informații într-un singur răspuns

În trei dintre cele 29 de cereri Terra–Sol păstrate, apelurile au găsit numele și orașul, dar utilizatorul a văzut doar orașul.
Pe meniul de 66 de operații, toate cele 18 controale cu cele două constatări au afișat doar ultima valoare raportată.
Un apel suplimentar, încercat într-o copie izolată, a livrat ambele valori cu trimiteri la faptele active. Meniul public, modelele și datele au rămas neschimbate.

## Unde se pierde informația

[Am verificat](baseline.mjs) toate programele cu mai multe apeluri `tool.dialog-report` din [pilotul Terra–Sol](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/simulated-conversation-human-terra-sol-v1). Indicii încep de la zero. Toate cele trei cereri sunt despre numele și orașul aceleiași persoane. Fiecare oraș fusese corectat între timp.

În [executor](../../browser/editor-vm.mjs), funcția `answer` atribuie textul lui `response` la fiecare apel. Toate rapoartele produc câte un `vm.result` vizibil în jurnal. La final se livrează numai ultimul text. Repetarea apelurilor nu construiește un răspuns compus. Din contractele și măștile celor 66 de operații, unicul argument care acceptă `dialog.finding` este `tool.dialog-report.finding`. Nicio operație nu primește `vm.result` ca argument.

[Controalele](baseline.json) refac fiecare cerere din starea originală prin executorul comun și verifică textul și starea finală exactă. După aceleași două citiri, am încercat raportarea fiecărei valori separat, ambele ordini și cele două repetări. Inversarea ordinii mută lipsa de la nume la oraș. Oprirea după două citiri fără raport este respinsă. Aceasta verifică ruta de raportare cu dovezi din sesiune. Nu am enumerat toate programele posibile și nu considerăm o frază coincidentă din altă sursă drept dovadă.

## Extensia încercată

[Contractul](schemas/tools/paired-report.sop) adaugă `tool.dialog-report-pair first=$... second=$...`. Fiecare argument trebuie să indice o constatare cunoscută, obținută deja printr-o citire. [Rezultatul](schemas/worlds/paired-report.sop) este `dialog.paired-report`. Legătura `by` arată apelul cu ambele constatări. Legăturile `first` și `second` arată afirmațiile active `dialog.claim`, cu autor, moment și valoare.

[Toolul](provider.mjs) acceptă doar câmpuri distincte ale aceleiași persoane, confirmate de o singură afirmație pozitivă activă pentru fiecare câmp. Verifică identitatea, câmpul, momentul și valoarea. Nu poate afirma date din alte sesiuni, salva fapte, schimba desenul ori suprascrie un răspuns anterior în aceeași tranzacție. Etichetele vizibile se iau din declarațiile `dialog.predicate`. Formularea este intenționat simplă. Alegerea persoanei, a câmpurilor și a ordinii rămâne în program.

[Reluarea](replay.mjs) păstrează rezolvarea subiectului și citirile existente. Elimină consultarea nefolosită a proprietarului și rapoartele separate, apoi leagă noul apel de identificatorii obținuți efectiv. Programele sunt controale construite pentru verificarea executorului. Niciun model nu a fost reantrenat ori acreditat cu aceste răspunsuri.

| Sesiune și tură | Original | Răspuns experimental | Dovezi active |
|---|---|---|---|
| 2725… · 3 | Oslo. | Name — Julia. Home city — Oslo. | claim.0.0 și claim.4.0 |
| 67f4… · 4 | Boston. | Name — Ion. Home city — Boston. | claim.0.0 și claim.6.0 |
| 7c62… · 7 | Oslo. | Name — Axel. Home city — Oslo. | claim.6.0 și claim.10.0 |

[Programele și rezultatele complete](replay.json) includ și raportarea în ordine inversă. În fiecare caz starea salvată este identică octet cu octet cu cea a programului inițial. După redeschidere, toate cele patru cereri ulterioare cu program comis au refăcut răspunsul și starea originale. Alte două cereri din sesiunea 7c62… fuseseră anulate. Pentru acestea am verificat doar că starea din înregistrare rămâne identică.

Cele [șapte teste](verify.mjs) verifică izolarea meniului inițial și refuzurile pentru dubluri, referințe inexistente sau de tip greșit, valori necunoscute, răspuns deja emis, continuare după raportul final, o valoare retrasă și amestecarea persoanelor. Testele de tranzacție verifică și că eșecul nu modifică sesiunea de plecare.

## Plan local de integrare

1. După închiderea rundei care folosește semnăturile existente, revizuim înregistrarea [proprietarului](worlds/modules.sop) și [contractul de rezultat](worlds/effects.sop). Tipul se poate integra în modulul de dialog fără importuri suplimentare. Este necesară o extensie a distribuirii apelurilor în `experiments/schema_tools/frames.mjs`. [Pregătirea locală](stage.py) scrie diferența în `$R/paired-report/dispatch.patch` și o aplică exclusiv unei copii externe.
2. Pentru o ediție nouă trebuie să se declare explicit meniul și amprenta lui, să se înregistreze aceeași extensie la pregătirea programelor și la restaurarea în browser și să se testeze programul în toate adaptoarele. Modelul cu 66 de operații nu poate selecta operația nouă.
3. Evaluarea trebuie să urmeze cele două legături până la sursele active și să verifice că ambele valori au ajuns în text. Includeți și cereri cu un singur răspuns, valori absente și mai multe persoane. Aceste trei exemple rămân diagnostic. Nu modificăm etichetele pilotului.

## Reproducere locală

Din rădăcina WireVM, cu distribuția de verificare a meniului `typed`, repo-ul de date alături și Node 22. Nicio cerere API sau sarcină GPU. Se verifică amprentele tabelelor de replici pe octeții decomprimați. Scriptul de pregătire generează doar fișiere sub `$R/paired-report`.

```sh
source experiments/diagram_dialogue/env.sh
export R="$(realpath "$DR")/references-round" WIREVM_READER=rvss
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
D=experiments/paired-report
mkdir -p "$R/paired-report"
nice -n 15 node "$D/baseline.mjs" > "$R/paired-report/baseline.json"
nice -n 15 python -B "$D/stage.py"
nice -n 15 node "$D/replay.mjs" > "$R/paired-report/replay.json"
nice -n 15 node --test --test-concurrency=1 "$D/verify.mjs"
cmp "$R/paired-report/baseline.json" "$D/baseline.json"
cmp "$R/paired-report/replay.json" "$D/replay.json"
```
