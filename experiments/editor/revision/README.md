# Ce învață modelele din comenzile noi de desen

Am executat 370.865 de cereri din [setul comun](https://github.com/ml-circuits-research/sop-llm-dataset/tree/a5083987a5882a94c7d9c37ac15ea7f10d420373/dataset/assistant/editor-v2) și am antrenat cele trei modele pe aceleași 345.324 de cereri.<br>
Pe 13.213 cereri, toolLLM rezolvă 88,9%, toolVSS 86,3% și wireVSS 86,2%. Pe cele 128 de dialoguri separate, wireVSS încheie corect 98, toolVSS 70 și toolLLM 62.<br>
Păstrăm [modelele noi](../../../models/editor/revision) separat de [versiunea publică](../selection/README.md). [Comparația completă](comparison) documentează diferențele dintre modele și problema alegerii săgeții.

## Ce pot demonstra datele

| Partiție | Sesiuni | Cereri |
|---|---:|---:|
| Antrenare | 269.970 | 345.324 |
| Dezvoltare | 11.538 | 12.328 |
| Test | 12.047 | 13.213 |

Cele 247.087 de cereri vechi de antrenare rămân în modulele originale. Am adăugat 98.237 de cereri de antrenare din scenarii generate. Am păstrat textul, sintaxa citită de rVSS, starea publică, apelurile SOP și rezultatele executării lor. 88.956 de cereri de antrenare folosesc mai multe apeluri, 4.270 conțin numere negative, iar 4.253 de sesiuni au cel puțin șase cereri. Cele 469.860 de apeluri de antrenare acoperă toate cele 47 de operații. Pentru `find` lipsesc însă teste în acest set.

[Manifest și excluderi](dataset.json) · [Reexecuție din fișierele comprimate](verified.json) · [Acoperire per operație](operator-coverage.csv) · [Contracte noi](../../../schemas/tools/gestures.sop)

Am păstrat neschimbate partițiile vechi și am respins sesiuni întregi când lipsea o valoare, geometria era invalidă sau aceeași formulare normalizată trecea între partiții. Formalizările noi au o cheie de cache care include codul de tokenizare. Excluderile acoperă și textele probelor de gesturi și permutări. Numele, vocabularul și tiparele pot apărea în mai multe partiții. Cele 107.810 cereri noi, incluzând dezvoltarea și testul, provin din scenarii de editor. Nu aduc dialoguri umane independente. Sursa WebMeet rămâne intactă.

Modelul pe fire vede ordinea aparițiilor unei chei și rolurile capetelor fiecărei săgeți. O deplasare folosește axa și distanța furnizată de utilizator. Redimensionarea precizează marginea fixă sau centrul. O îndoire deplasează singurul punct de control al săgeții, pornind de la mijloc dacă acesta lipsește. Când sunt mai multe puncte, operația cere precizarea celui ales. Unghiurile arbitrare și traseele cu mai multe coturi nu sunt evaluate aici.

## Rezultatele inițiale pentru cele două modele pe fire

Am folosit șase treceri prin date, cu aceeași ordine și 8.094 de actualizări pentru fiecare model. Am ales minimul pierderii de dezvoltare, trecerea 4 pentru [wireVSS](wireVSS-fit.json) și 5 pentru [toolVSS](toolVSS-fit.json). La test se execută predicțiile modelului în ordine. Efectul se compară cu starea așteptată după fiecare cerere. O altă secvență de apeluri poate primi punctaj complet. La conversație, categoria de răspuns este doar un indicator aproximativ al naturaleții.

| Probă | Din câte | wireVSS | toolVSS |
|---|---:|---:|---:|
| Cereri din toate modulele | 13.213 | 11.388 | 11.404 |
| Cereri din modulele originale | 8.137 | 7.309 | 7.332 |
| Aranjări în coloană din testul original | 92 | 92 | 92 |
| Cereri din modulele noi | 5.076 | 4.079 | 4.072 |
| Mutări relative | 736 | 734 | 692 |
| Coordonate | 240 | 240 | 237 |
| Redimensionări | 650 | 581 | 538 |
| Săgeți | 1.454 | 1.454 | 1.366 |
| Forme | 476 | 467 | 476 |
| Aranjări noi | 553 | 316 | 479 |
| Font | 127 | 3 | 0 |
| Memorie și desen, toate cele șase ture corecte | 92 sesiuni | 0 | 0 |
| Editări nesolicitate pe întregul test | 3.689 | 5 | 3 |
| Dialoguri de desen reformulate, corecte la toți pașii, panou separat | 128 | 98 | 70 |

[Pe module și pe pas](effects.json) · [wireVSS](wireVSS-test-report.json) · [toolVSS](toolVSS-test-report.json) · [Intervale de încredere](paired.json)

Pe întregul test diferența toolVSS minus wireVSS este de +0,12 puncte procentuale, cu interval de 95% între −0,34 și +0,59. Pe cele 128 de dialoguri de desen reformulate, wireVSS conduce cu 21,88 puncte, între +14,06 și +30,47. Am folosit 10.000 de reeșantionări pereche ale sesiunilor, condiționat de câte o antrenare. Repetarea tiparelor în scenariile generate limitează generalizarea acestor intervale.

### Ce maschează scorul global

* În „Call me Grace. I will call you Marco.” ambele atribuie Grace asistentului și Marco utilizatorului. Aceeași inversare apare în 92/92 de sesiuni cu aceeași formulare și alte nume. Apoi toate cele 368 de editări au efectul corect în ambele modele. Eroarea persistă în memorie și toate cele 552 de ture pierd punctajul pentru starea completă. La întrebarea finală wireVSS alege proprietarul corect de 92 de ori, toolVSS de 37. Valoarea memorată rămâne inversată.
* Cererile de tip „Use a font size of 38 pixels for Reply.” diferă de formulările de antrenare. În 66 de ratări wireVSS a folosit o proprietate invalidă, iar în 31 a încercat să schimbe forma. Executarea uneltelor cu apelurile corecte trece. Eșecul este la alegerea apelului sau a argumentului.
* Din trei săgeți, generatorul alege două ținte și lasă ultima săgeată ca distractor. Am păstrat textul, am schimbat între ele numele nodului destinație și al celui de-al treilea nod și am recalculat efectul prin execuție. Cu pachetele pe 8 biți, [wireVSS](wireVSS-third-edge.json) rezolvă 1.423/1.454 și [toolVSS](toolVSS-third-edge.json) 1.362/1.454. Aceasta este o probă de sensibilitate. Diferă și precizia numerică față de tabelul principal. O ediție viitoare ar trebui să aleagă independent locul săgeții și ținta.
* În [Chromium cu pachetele locale](gestures.csv), ambele modele reproduc exact toate cele opt mutări și patru redimensionări, atât la descriere relativă, cât și la coordonate. Comparăm SVG-ul, selecția și absența unei clarificări cu operația Direct. Aceste 12 gesturi sunt o probă de regresie. Python și JavaScript au fost de acord la toate cele 287 de exemple de paritate pentru fiecare model, inclusiv refuzurile.

## Reproducere

Din rădăcina sop-wireVM, cu mediul din [ghid](../README.md), repo-urile vecine pentru cititor, date, SOP World și demo, plus modelul de bază local pentru tokenizarea FunctionGemma. Pentru un set deja publicat se pot omite primele două comenzi Python. Modul implicit încarcă versiunea publică. Variabila de mediu separă antrenările și arhivele.

```sh
source experiments/diagram_dialogue/env.sh
export WIREVM_EDITOR_VERSION=2
N=experiments/editor
mkdir -p "$DR/next"
python "$N/revision_clients.py"
python "$N/revision.py"
python "$N/verify_revision.py"
python "$N/coverage.py"
python "$N/gemma_data.py"
python "$N/wire_data.py"
python "$N/bind.py"
for m in wireVSS toolVSS; do
  python "$N/wire_fit.py" "$m" 6
  python "$N/compare.py" "$m" dev cuda
  python "$N/compare.py" "$m" test cuda
  python "$N/third_edge.py" "$m"
done
python "$N/distribute.py" catalog wireVSS toolVSS
python "$N/release.py"
python "$N/parity.py" && node "$N/parity.mjs"
# Pe localhost:8789 se servește nlu-demo/docs. Testul încarcă arhivele locale explicit.
DB="$DR/next" EDITOR_CANDIDATE="$DR/next/dist" node ../nlu-demo/tests/gesture-language.mjs http://127.0.0.1:8789/ wireVSS toolVSS
python "$N/revision_report.py"
```

Conversia pentru FunctionGemma a păstrat exact serializarea apelurilor pe cele 357.652 de cereri de antrenare și dezvoltare. Acesta este un control al datelor. [Rezultatele toolLLM](comparison) includ timpii, alegerea operațiilor, efectul în editor și testul în Chromium.
