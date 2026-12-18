# Categoria substantivului folosit ca rol

Am verificat toate cele 155.147 de cereri de antrenare și 3.735 de dezvoltare în care primul apel este `tool.frame-link`.
În 1.612 din 1.903 cereri cu roluri noi, biblioteca oferă categoria cerută. Doar în 312 dintre ele există o singură pereche cuvânt–categorie în întreaga cerere.
Merită testat un indiciu public, cu sursă și cu toate variantele păstrate. Nu am schimbat politica, datele, executorul sau meniul.

## Ce înseamnă un rol nou

În apelul `frame-link(parent, relation, role, kind)`, `role` indică un `vm.value` al cititorului, iar `kind` o declarație `dialog.category`. Măsurăm categoria de bază. `fresh.person` și `kind.person` se numără ambele ca persoană. Alegerea între o identitate nouă și una existentă rămâne separată.

În antrenare apar 314 forme de rol, în dezvoltare 110. Dintre ultimele, 35 lipsesc ca argument de rol din antrenare, după normalizarea majusculelor și a spațiilor de la margini. Acestea acoperă **1.903 din 3.735** cereri, dintre care 512 cu „trainer” și 500 cu „supervisor”. Cuvintele pot apărea în alte poziții în antrenare. Numerele sunt pe cereri, înainte de ponderare. La numărarea fiecărei perechi distincte rol–categorie o singură dată, biblioteca oferă categoria în **31 din 35** cazuri.

Am inclus și modulele suplimentare. [Diagnosticul anterior](../references/role_coverage.py) inspecta greșelile doar în domeniul `dialog`. Cele două analize au aceeași bază de antrenare. Am verificat că fiecare cerere cu `frame-link` din ediția curentă are un singur astfel de apel și că acesta e primul. Toate rolurile cerute există deja ca valori identificabile în intrare. La antrenare 11 valori provin din mai multe fire de sintaxă, în dezvoltare niciuna. Cititorul deduplică o valoare într-un singur fir și reține sursele distincte. Repetarea în aceeași sursă nu se poate număra din `vm.evidence`.

## Ce există la prima alegere

[Auditul](audit.py) verifică amprentele intrărilor `typed` și extrage din firele codate doar prefixul public de dinaintea primei decizii. Pentru fiecare `vm.value` verifică ambele coduri ale valorii. [Procesul care produce ipoteze](evidence.mjs) primește numai cele 35.827 de circuite sintactice distincte. Reconstituie valorile cu același cod JavaScript de percepție, fără etichete, predicții sau identificatori de împărțire. Face aceeași căutare pentru toate cuvintele. Abia la evaluare comparăm fiecare pereche cu argumentele de referință.

| Observație privind rolul de referință | Antrenare | Dezvoltare | Din dezvoltare, roluri noi |
|---|---:|---:|---:|
| Valoarea cerută există | 155.147 | 3.735 | 1.903 |
| Fir `frames.value-kind` pe valoare | 4.037 | 32 | 0 |
| Categoria se poate citi direct din înregistrarea indicată | 4.022 | 32 | 0 |
| Același rol și categoria într-un fapt anterior | 65.613 | 1.804 | 663 |
| Mai multe entități au același rol în stare | 10.888 | 394 | 129 |
| Dicționarul actual de consens cunoaște forma | 73.824 | 1.145 | 295 |
| Consensul coincide cu eticheta | 73.196 | 1.137 | 295 |

[Observatorul actual](../../browser/value-observations.mjs) indică înregistrări și câmpuri. O indicație către un câmp nu stabilește categoria unui rol. Pentru starea anterioară căutăm același cuvânt în `dialog.entity` sau `frames.role` și o categorie în `dialog.claim` despre aceeași entitate. Categoriile pot coincide chiar când identitatea rămâne ambiguă. În 648 de exemple de antrenare și 108 de dezvoltare toolul executat corect întoarce categoria `unknown`. Scorăm argumentul cerut, separat de rezultatul toolului.

Consensul din [WordNet](../../wirevm/tools/role_types.py) cuprinde 52.555 de termeni pentru care toate sensurile de substantiv au aceeași categorie recunoscută. [Executorul](../../browser/editor-dialogue.mjs) îl consultă după alegerea argumentelor și îl aplică numai în anumite condiții legate de pronume și de starea existentă. Tabelul arată câte potriviri posibile ar exista dacă informația ar fi disponibilă mai devreme.

## Ce ar mai putea vedea modelul

Folosim cele [șapte corespondențe existente](../../worlds/k.words/roles/categories.sop) din WordNet spre categoriile publice. În datele SOP citim sensurile substantivelor și sinonimele din `k.words`, tipuri și relații explicite `is_a` sau `kind_of` din `k.animals`, `k.people`, `k.kinds` și `k.commonsense`. O categorie trebuie să fie declarată în catalog. Folosim numai legăturile directe, fără inferență din definiții. „Biblioteca” de mai jos include și dicționarul de consens al executorului. „Complet” adaugă indexul original de substantive WordNet 3.1, verificat după amprentele folosite la construirea dicționarului. „Cu leme” folosește suplimentar variantele propuse de `lemmatiseWord` din soplang-nlu.

| Variante de căutare | Categoria prezentă în antrenare | În dezvoltare | Roluri noi | Perechi propuse pe rolul nou corect | Perechi propuse pe toate valorile în cele 1.903 cereri |
|---|---:|---:|---:|---:|---:|
| Biblioteca, forma literală | 125.339 | 3.053 | 1.612 | 2.144 | 5.175 |
| Biblioteca cu leme | 127.199 | 3.086 | 1.612 | 2.666 | 6.539 |
| Complet, forma literală | 128.874 | 3.078 | 1.612 | 2.160 | 5.709 |
| Complet cu leme | 130.734 | 3.111 | 1.612 | 3.194 | 8.099 |

Pentru forma literală din bibliotecă, perechea etichetată apare în **80,8%** din antrenare și **81,7%** din dezvoltare. Dintre perechile propuse pe cuvântul de referință, **65,5%** și respectiv **68,5%** coincid cu eticheta. Incluzând toate cuvintele disponibile, aceeași proporție scade la **31,8%** și **32,6%**. Aceasta este precizia față de eticheta unică a apelului. O ipoteză despre alt substantiv din frază poate fi lexical corectă.

Pe roluri noi, 1.122 din cele 1.612 potriviri literale nu aveau nici categorie asociată în starea anterioară, nici indiciu de tip pe acea valoare. Pentru 532 de cereri există mai multe categorii pe rolul corect, iar pentru 1.253 există mai multe valori marcate. Numai 295 dintre cele 1.612 potriviri au o singură categorie fără sensuri nemapate cunoscute. Chiar și un singur rezultat trebuie tratat ca ipoteză.

„Trainer” are sensurile persoană și obiect. Cu formele propuse de lematizator apar în plus eveniment și grup. „Supervisor” poate indica o persoană, dar are și un sens fără categorie disponibilă. „Lecture” și „rehearsal” au împreună 259 de apariții pentru care căutarea completă nu propune categoria cerută. Am citit exemplele din [rezultate](results.json) după numărătoare.

## Ce greșesc modelele publicate

Folosim jurnalele autonome ale celor două modele publicate cu 66 de operații. Alinierea verifică sursa, sesiunea, numărul replicii, textul, rolul și categoria fiecărei referințe. Tabelul se limitează la cazurile în care efectul stării anterioare coincide cu referința după [regula publicată](../references/runner.mjs). Aceasta nu verifică fiecare detaliu intern al jurnalului. Modelele ajung la stări diferite, de unde și numitorii diferiți. Succesul privește efectul strict al întregii cereri.

| Model | Rol văzut | Rol nou | Prima eroare la rol, dintre cele noi | Prima eroare la categorie, dintre cele noi |
|---|---:|---:|---:|---:|
| toolVSS | 1.593/1.618 (98,5%) | 203/858 (23,7%) | 414 | 224 |
| wireVSS | 1.761/1.773 (99,3%) | 327/957 (34,2%) | 135 | 478 |

În ordinea argumentelor, rolul precedă categoria. O eroare la rol poate coexista cu una la categorie. Dintre cele 414 prime erori de rol la toolVSS, în **350** biblioteca literală susține perechea cerută și nu oferă nicio categorie pentru cuvântul ales de model. Dintre cele 478 prime erori de categorie la wireVSS, în **388** biblioteca susține categoria cerută și nu o propune pe cea aleasă. În toate aceste 388 lipsește și o categorie asociată aceluiași rol în starea anterioară. Aceste contraste arată unde ar exista informație suplimentară. Frecvența termenilor, structura cererilor și lungimea conversațiilor pot diferi între grupuri. Câștigul real necesită o comparație controlată.

## Comparația propusă, încă nerulată

Păstrăm meniul de 66 de operații, encoderul, datele, ordinea, ponderile și condiția de oprire. Pentru fiecare model comparăm intrarea de azi cu aceeași intrare îmbogățită de un observator public. Observatorul ar emite pentru fiecare pereche atestată legăturile spre `vm.value`, categoria declarată și sursa verificabilă. Pornim cu forma literală din biblioteca existentă. Toate opțiunile rămân permise, inclusiv clarificarea. Observatorul nu poate decide identitatea și nu scrie fapte în lume.

Trebuie rulat înaintea alegerii operației, pe toate cererile, inclusiv desen și conversație socială. Pe rândurile auditate, adăugarea ipotetică a unui fir pe pereche la lungimea programului corect ar depăși 256 de poziții în zero cazuri. Înainte de antrenare trebuie verificate și restul cererilor, costul surselor și reprezentarea exactă. Măsurăm efectul autonom, primele erori de rol și categorie, diferența pe termeni cunoscuți și noi, ambiguitatea și eventualele regresii la desen. Un control cu același număr de fire și asocieri permutate poate separa efectul adreselor de cel al legăturilor informative.

## Reproducere

Din rădăcina proiectului, cu [intrările typed](../compare/README.md), distribuția de verificare, [jurnalele de dezvoltare](../references/README.md) în `$R` și indexul WordNet 3.1 din `$DR/raw-wordnet/{lexnames,data.noun.gz}`. Scriptul verifică datele locale și scrie doar agregatele în [results.json](results.json). Fără antrenare, API sau GPU. Nu folosește setul de test, confirmarea sau datele proprietarului.

```sh
source ~/nlp-venv/bin/activate
source experiments/diagram_dialogue/env.sh
export R="$(realpath "$DR")/references-round" WIREVM_READER=rvss
export PYTHONPATH="experiments/compare:experiments/editor:$PYTHONPATH"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
nice -n 15 python -B experiments/role-observations/audit.py
```

## Observatorul experimental, fără antrenare

Am implementat o [extensie JavaScript portabilă](../../browser/experimental/role-observations/provider.mjs), activată explicit la construirea unei instanțe. Se adaugă la rezultatele `tool.observe-types` pe fiecare cerere, inclusiv la desen. Meniul rămâne la 66 de operații. Cele două tipuri noi pot fi citite de model, dar nu devin argumente legale ale operațiilor. Starea salvată nu se modifică.

- [Schema](schemas/frames/role-observations.sop) declară `frames.role-source` pentru valoarea citită, baza literală, înregistrarea verificabilă și incertitudinea sursei. `frames.role-match` are legături tipizate către același `vm.value`, o declarație `dialog.category` și propria dovadă. Fiecare pereche distinctă valoare–categorie are un martor. Mai multe sensuri din aceeași categorie împart un martor. Toate categoriile atestate pentru formă se emit împreună.
- Pentru consens, martorul este rândul identificat de forma literală în `worlds/k.words/roles/roles.tsv.gz`. Pentru o categorie suplimentară folosim identificatorul primei înregistrări SOP care o atestă în ordinea deterministă a [indexului](noun-index.mjs). `partial=true` marchează propunerile care nu beneficiază de consens unic. Termenii fără categorie cunoscută nu generează o clasificare implicită.
- [Modulul](worlds/frames/modules.sop), [limitele](worlds/frames/boundary.json) și [rezultatele](worlds/frames/effects.sop) se compilează numai pentru extensie. Registrul activ verifică recursiv toate fișierele SOP din `schemas/`. De aceea schema provizorie stă lângă experiment. Constructorul verifică proprietarul, importurile directe, referințele permise și contractul de rezultate fără drepturi de scriere.
- [Constructorul](build.mjs) nu citește date de învățare ori de evaluare. Verifică amprentele proiecției existente. La încărcare se verifică atât amprenta JSON-ului necomprimat, cât și cea a consensului din instanța gazdă. La fiecare cerere se verifică originea în firele curente, referințele, categoria, înregistrarea și completitudinea ipotezelor. Un martor lipsă, o legătură spre altă valoare ori o categorie de identitate nouă sunt respinse.
- [Verificarea](verify.mjs) încarcă atât configurația nativă din pregătirea datelor, cât și cea reconstruită pentru browser. Verifică argumentele permise, ambiguitatea, erorile de sursă, firele, intrările ambelor interfețe, pozițiile țintă și starea la salvare și reîncărcare pe o sesiune de antrenare. Este o probă a codului comun în Node, fără un browser grafic sau o predicție neuronală.

### Conectarea la o viitoare comparație

Se înregistrează amprentele catalogului sursă înainte de atașare, pentru validarea modulelor originale. Separat, configurația experimentală trebuie să includă amprenta observatorului, codul său, schema extinsă și măștile recalculate. Amprenta datelor inițiale nu semnează noile observații. În copia destinată pregătirii datelor, apelul se face imediat după `combined`, înainte de `translator`, `open` și `modelInputs`. La inferență, se face imediat după `restoreMenu` și înainte de construirea proiecției sau încărcarea modelului. În ambele locuri se folosește obiectul returnat.

```js
import {attachRoleObservations} from '../../browser/experimental/role-observations/provider.mjs'
const experimental = await attachRoleObservations(runtime, jsonBytes, manifest.digest)
```

Instanța inițială rămâne disponibilă drept control. Cele două configurații împart biblioteca deschisă, care se închide o singură dată. `jsonBytes` conține pachetul decomprimat, iar `manifest.digest` trebuie să provină din configurația verificată a experimentului. Sunt necesare intrări recalculate și modele compatibile cu clasele suplimentare.

### Rulare locală a verificărilor

Cu mediul de mai sus, distribuția `typed` și biblioteca verificată din `runs/knowledge`, se poate construi extensia fără fișierele WordNet originale. Se refolosesc proiecția publicată și sursele SOP din acest depozit.

```sh
OUT="$R/role-observations"
nice -n 15 node --v8-pool-size=1 experiments/role-observations/build.mjs "$OUT"
nice -n 15 node --v8-pool-size=1 --test experiments/role-observations/verify.mjs
nice -n 15 python -B experiments/role-observations/positions.py
```

[Numărătoarea](positions.py) folosește toate rândurile inițiale de antrenare și dezvoltare. [Observatorul](observe.mjs) primește numai circuitele de sintaxă, o dată pentru fiecare circuit distinct. Pentru fiecare rând, codurile și ordinea tuturor valorilor citite trebuie să coincidă cu intrările semnate ale meniului inițial. Lungimea finală este lungimea programului original plus două fire pentru fiecare pereche atestată. Numărătoarea verifică spațiul pentru programele corecte. Predicțiile autonome pot urma alte trasee. Nu s-au măsurat tokenii toolLLM.

### Rezultate de fezabilitate

[Construcția](build-results.json) adaugă 5.135 de perechi la consensul deja disponibil. Indicele acoperă 56.454 de forme, 1.130 cu mai multe categorii. Pachetul suplimentar are 234.389 de octeți, respectiv 37.608 octeți gzip. Pe mașina de lucru construcția a durat 5,07 secunde cu prioritate redusă. La repetare JSON-ul necomprimat a fost identic octet cu octet. Atașarea în procesul de măsurare a durat 433 ms. Niciuna dintre durate nu măsoară latența pe dispozitivul utilizatorului.

[Am verificat](positions.json) 476.489 de circuite distincte, reprezentând 891.655 de cereri. Numărul de poziții include marcajele de decizie și toate rezultatele de pe traseul corect.

| Cereri | Cu ipoteze | Maxim inițial | Maxim cu observator | Percentila 95 | Peste 256 |
|---|---:|---:|---:|---:|---:|
| 871.051 de antrenare | 750.507 | 166 | 202 | 75 | 0 |
| 20.604 de dezvoltare | 17.652 | 130 | 164 | 74 | 0 |
| Dintre cele de dezvoltare, 11.506 de desen | 9.905 | 80 | 103 | 75 | 0 |
| Dintre cele de dezvoltare, 3.735 cu primul apel `frame-link` | 3.503 | 60 | 78 | 63 | 0 |

La primul apel `frame-link` numărul de perechi propuse coincide exact cu auditul lexical inițial, 393.716 la antrenare și 9.367 la dezvoltare. Faptul că observatorul marchează și 9.905 cereri de desen justifică măsurarea separată a eventualelor regresii. Efectul asupra calității rămâne de măsurat prin antrenări comparabile.
