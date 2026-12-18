# Intrarea experimentală pentru două treceri peste referințe

Reluarea folosește exact programele, ordinea și împărțirile de antrenare și dezvoltare ale meniului `typed`.
Modificarea constă în ipoteze publice cu surse despre categoriile valorilor din cererea curentă.
Fișierele sunt temporare, în stocarea externă. Pregătirea și verificarea se fac pe CPU, fără antrenare.

## Ce se recalculează

1. [Pregătirea](prepare_roles.py) recitește manifestele, amprentele și loturile originale din `recipes.batches`. Verifică semnăturile înainte și după execuție. Loturile termină în ordinea intrării chiar când workerii lucrează în paralel. Se exclud aceleași concepte rezervate ca în control. Nu se citesc cereri din test.
2. [Procesul Node](encode-roles.mjs) apelează [adaptorul de referințe](policy.md) și executorul comun. Rulează inclusiv replicile de context pentru starea corectă a fiecărei cereri. La fiecare alegere, ținta se calculează pe prefixul existent. Observatorul citește doar valorile deja emise de soplang-nlu. Schema cere o sursă literală pentru fiecare ipoteză. O depășire de capacitate întrerupe pregătirea.
3. `wire.npz` păstrează structura nativă și adaugă lungimile originale, intervalele de inserare și amprenta ediției. Codarea legăturilor rulează cu [același script JavaScript](../references/recode.mjs). Directorul final apare numai după terminarea scrierii în directorul temporar. O destinație existentă oprește construirea înainte de scriere.
4. [Verificarea separată](verify_roles.py) inversează deplasările indicilor. Compară fiecare operație și fiecare argument. Verifică domeniile de tip, întregul conținut al firelor originale după recodarea standard pentru rețelele cu legături, fiecare muchie și fiecare limită a prefixului. Verifică și că firele noi indică aceeași valoare, o categorie admisă și sursa corespunzătoare. Programul confruntă rezultatele cu recensământul independent din [positions.json](positions.json).
5. [Încărcătorul](role_data.py) cere explicit directorul și amprenta verificării. Refuză o probă mică, o amprentă greșită sau cod schimbat. Calculează ordinea exact ca `Data.order` pe lungimile originale. Păstrează lungimile noi pentru limitele intrărilor și calculul rețelei. Altfel sortarea pe lungimi ar schimba loturile în comparația cu martorul.

## Verificarea din 18 decembrie 2026

| Set | Cereri cu ținte | Cu cel puțin o ipoteză | Ipoteze | Poziții maxime din 256 |
| --- | ---: | ---: | ---: | ---: |
| Antrenare | 871.051 | 750.507 | 2.488.991 | 202 |
| Dezvoltare | 20.604 | 17.652 | 59.290 | 164 |

Fiecare ipoteză a adăugat două fire. Numărul de poziții a crescut de la 40.085.115 la 45.181.677, cu 12,71%. Toate cele 2.309.854 de decizii, inclusiv opririle, au păstrat operația și argumentele inițiale. Din 3.399.302 argumente, 390.824 indică acum poziții diferite. După inversarea deplasării toate indică firele inițiale. Verificarea a acoperit 55.410.184 de legături în cereri, reprezentate prin 4.111.729 de legături în banca de fire distincte.

Ordinea celor 904.035 de prezentări ponderate pe trecere coincide cu cea salvată pentru ambele modele în fiecare dintre primele cinci treceri. S-a verificat încărcarea pe CPU. Aceste comparații privesc pregătirea și ordinea datelor. Nu s-a antrenat niciun model.

[Rezultatele și amprentele](training-input.json) includ valoarea `verification_sha256` necesară încărcării, sub cheia `verification`. Pentru această ediție este `3d9db61a16b659dc0dc8a483cc1caae8b47b534682fb69ed9eb658204adb8609`.

## Reproducere

Pornește din rădăcina depozitului, cu ediția `typed` pregătită, biblioteca locală, banca originală din `$R/bank` și cele două `selected.json` din `$R/seed-731/twice-{toolVSS,wireVSS}` pentru verificarea ordinii. [Procedura de referință](../references/README.md) descrie proveniența lor. [Pachetul de observații](README.md) trebuie să corespundă amprentei deja verificate. Pentru o copie nouă se folosește o rădăcină separată cu aceleași intrări semnate.

```bash
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export R="$(realpath "$DR")/references-round" WIREVM_READER=rvss
export PYTHONPATH="experiments/references:experiments/compare:experiments/editor:$PYTHONPATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
d=experiments/role-observations
nice -n 15 python3 -B "$d/prepare_roles.py" --small
nice -n 15 python3 -B "$d/verify_roles.py" --small
nice -n 15 python3 -Bu "$d/prepare_roles.py" --full --workers 4
nice -n 15 python3 -B "$d/verify_roles.py" --full
```

Pentru directoare deja pregătite rulează doar verificarea. Proba mică folosește sesiunile din [policy.md](policy.md). Cele 4 cereri de context adaugă 4 ipoteze la proba JavaScript. În banca de ținte rămân 266 de ipoteze pe 99 de cereri, 311 decizii și 566 de argumente, dintre care 111 mutate. Nu se recalculează prin aproximare identitatea pe baza valorii textuale. Se compară indicii după harta exactă a inserărilor.

## Folosirea ulterioară

Directorul separat este `$R/role-observations/training-input`. `prepared.json` identifică sursele și fișierele rezultate. `verification.json` leagă verificarea independentă de acea amprentă și de codul de încărcare. Amprentele SHA-256 verifică integritatea prin comparare cu exemplarul publicat.

Cu directorul experimentului adăugat în față pe `PYTHONPATH`, `role_data.load_inputs(path, verification_sha256)` verifică și încarcă numai pe CPU. Pentru un viitor job GPU, `role_data.references(path, verification_sha256)` construiește o subclasă a `References` cu `variant='twice'`. Folosește exact `References.batch` și `model.make` din experimentul de referință. Construcția cu alocări CUDA rămâne de verificat la acel pas.

Pentru o antrenare viitoare trebuie folosit un director propriu de salvări și un identificator de model care include amprenta verificării. Exportul va prelua `data.menu['dataset']` și `data.roles`. Evaluarea va apela `referencePolicy` cu `editionOptions('roles')` după restaurare. Procedurile vechi de export și evaluare păstrează adresele ediției de control. Nu au fost modificate. Nu se poate raporta câștig de calitate înainte de antrenarea și compararea modelelor.
