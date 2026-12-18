# Roluri în aceeași intrare la codare și inferență

În 32 de sesiuni de antrenare, toate cele 311 decizii au primit aceleași fire la pregătirea țintelor și la reluarea prin interfața de inferență.
Cele 270 de ipoteze au fiecare o sursă. Lista operațiilor, efectele lor, replicile și stările salvate au rămas neschimbate.
Varianta este separată de distribuția activă. Influența asupra calității răspunsurilor rămâne de măsurat prin antrenare.

## Ce se poate folosi acum

[Adaptorul portabil](reference-policy.mjs) se activează explicit după `combined` sau `restoreMenu`. Ambele căi folosesc [aceeași cerere](../compare/inference.mjs), același observator și aceeași implementare a rețelei de referințe. Varianta `control` păstrează intrarea originală. Varianta `roles` adaugă ipotezele [observatorului verificat](README.md) înaintea primei alegeri. Nu apare nicio operație în plus pentru model.

Fiecare `frames.role-match` indică valoarea din cerere, categoria disponibilă și un `frames.role-source` care justifică asocierea. Categoriile alternative rămân prezente. Niciuna dintre ipoteze nu devine argument admis sau fapt memorat. La trecerea următoare se pornește din nou de la starea comisă și circuitul citit de soplang-nlu.

[Reluarea](replay.mjs) acceptă aceleași loturi JSONL de sesiuni ca `experiments/compare/encode.mjs typed`. O linie `null` cere descrierea. O linie cu un lot produce aceleași chei ale băncii de fire, indicii și țintele pas cu pas. Pentru rețete comune, traducerea apelurilor originale rulează separat și se verifică egalitatea stării SOP, a răspunsului și a desenului. Pentru modulele cu 66 de operații se verifică și răspunsul de referință. Cererile de context schimbă starea fără a produce ținte. Niciun pas viitor nu intră în prefixul deciziei curente.

## Verificare pe CPU

Se folosesc ediția `typed` semnată, distribuția de verificare aferentă și biblioteca SQLite locală, conform [instrucțiunilor existente](README.md). Următoarele comenzi se rulează din rădăcina depozitului.

```bash
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export R="$(realpath "$DR")/references-round" WIREVM_READER=rvss
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
d=experiments/role-observations
# Dacă pachetul observatorului nu este deja construit
nice -n 15 node --v8-pool-size=1 "$d/build.mjs" "$R/role-observations"
nice -n 15 node --v8-pool-size=1 --test --test-concurrency=1 "$d/policy.test.mjs" "$d/verify.mjs"
```

[Rezultatele și amprentele](policy-check.json) provin din cele opt verificări trecute. [Selecția](sample.py) verifică proveniența rețetelor și citește numai antrenarea. Ia primele patru sesiuni eligibile din fiecare grup pentru a acoperi dialog social, desen, exemple cu context, apeluri de rol traduse și cele patru module suplimentare. Numerele de mai jos caracterizează proba tehnică.

| Măsură | Rezultat |
| --- | ---: |
| Cereri cu ținte, plus cereri de context | 99 + 4 |
| Decizii inclusiv STOP | 311 |
| Cereri cu ipoteze, inclusiv context | 102 din 103 |
| Cereri cu mai multe categorii pentru o valoare | 40 |
| Ipoteze și surse | 270 + 270 |
| Lungime maximă din cele 99 | 62 poziții |
| Prime ipoteze verificate pe două treceri | 102 din 102 |

[Testele](policy.test.mjs) verifică egalitatea la nivel de octet cu ieșirea codorului original pentru control. Pentru varianta cu observații reconstruiesc din banca de fire toate prefixele și compară fiecare poziție, clasă și țintă cu interfața restaurată din distribuție, în Node. Un apel ulterior schimbat lasă prefixul inițial intact. O legătură spre o poziție viitoare ar opri testul. Măștile păstrează opțiunile originale și exclud cele două tipuri adăugate.

Pentru prima ipoteză din fiecare cerere marcată am urmărit, cu propagarea JavaScript existentă, o singură componentă artificială de probă pe categoria declarată. După o trecere componenta ajunge în firul care atestă asocierea. După două ajunge și în valoarea din cerere. Testul arată că traseul informației există. Verificarea folosește coeficienți unitari și apeluri impuse. Nu exprimă o rată de succes a unei politici învățate.

Se poate verifica și comanda independentă, fără a stoca lotul.

```bash
nice -n 15 python3 -B "$d/sample.py" |
  nice -n 15 node --v8-pool-size=1 "$d/replay.mjs" roles |
  python3 -c 'import json, sys; x=json.load(sys.stdin); print(len(x["lens"]),len(x["gold"]),x["digest"])'
```

## Conectarea viitoare la antrenare

Pentru o evaluare în Node, `staged` este rezultatul lui `restoreMenu` în modul `typed`. Se folosește o singură instanță per experiment. În browser, opțiunile provin din manifestul verificat și din pachetul decomprimat, fără a importa scripturile de disc din `replay.mjs`.

```js
import {referencePolicy} from './reference-policy.mjs'
import {editionOptions} from './replay.mjs' // numai în Node

const policy = await referencePolicy(staged, editionOptions('roles'))
const predictor = await policy.load(compatibleZip, kernels)
const tx = policy.open(session, syntaxCircuits, text)
const result = await tx.predict(predictor)
```

Nu există încă un `compatibleZip` antrenat pentru această intrare. Încercarea încărcării oricăreia dintre cele două arhive publicate e respinsă. Câmpul `stamps` rămâne cel al surselor originale pentru verificarea modulelor. Identitatea nouă `edition.dataset` din descriere leagă proveniența inițială și implementarea experimentală de amprenta pachetului, schema rezultată, efecte și măști. Codul JavaScript poate rula separat fără a modifica surse înghețate.

La o viitoare antrenare, fluxul Python necesită o intrare separată. `compare/prepare.py` fixează executabilul de codare, `references/model.py` și `recode.py` fixează banca de intrare, iar `parity.py` și `fit.py` semnează exportul cu meniul vechi. Se vor indica explicit calea spre noua reluare, un director distinct pentru bancă și `edition.dataset` pentru export și încărcare. Se vor recalcula clasele, muchiile, dicționarul de roluri și amprentele. La evaluare se va aplica adaptorul imediat după restaurarea meniului. Nicio configurație activă nu a fost modificată. Nu s-au făcut antrenări, cereri API, verificări pe GPU sau rulări într-un browser grafic.
