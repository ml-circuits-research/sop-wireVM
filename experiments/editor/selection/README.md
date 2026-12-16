# Ordinea obiectelor și catalogul de forme

Am testat selecția în ordinea cerută, inclusiv toate cele șase permutări pe 60 de table noi.<br>
Pe cele 92 de aranjări vechi, wireVSS a trecut de la 8 reușite la 92 și toolVSS de la 9 la 92.<br>
[Demo-ul](https://github.com/ml-circuits-research/nlu-demo/commit/0fff369) păstrează cele două rețele inițiale și adaugă câte 15 ponderi pentru selecții. toolLLM rămâne neschimbat.

## Ce însemna 69%

În [prima comparație](../results.md), pe 1.783 de cereri cu mai multe apeluri, toolLLM rezolva 1.777 și wireVSS 1.655. Diferența era de 122. Dintre acestea 84 provin din aranjări în coloană, 92 față de 8. Raportul 84/122 este 68,9% din **diferența netă**, iar raportul 84/128 este 65,6% din erorile wireVSS pe cereri cu mai multe apeluri. Din cele 84 de ratări, 78 reutilizau același obiect în selecție. Celelalte șase produceau alt efect.

Cititorul păstra ordinea în același fir. Reprezentarea pentru alegerea obiectului reducea cele trei apariții ale lui `conjunct` la același rol. În proba de permutare, rolurile distingeau toate cele trei nume în 0/360 de cereri. Numerotarea aparițiilor din interiorul fiecărei chei le distinge în 360/360. Ordinea de declarare a firelor și identificatorii lor nu stabilesc ordinea selecției.

## Ce s-a schimbat

Am învățat din partiția train un adaos la scorurile pentru argumentele operațiilor care creează o selecție. Sunt 8.319 perechi și 1.927 de extinderi eligibile. Se păstrează alegerea operației și scorurile rețelei. Aceeași pondere se aplică oricărui nume cu același rol. În varianta de antrenare integrală numărul apariției intră direct în reprezentarea VSA.

Separat, catalogul de desen crescuse de la 11 la 23 de forme. Același cuvânt, de exemplu „arrow”, își schimba categoria la intrarea în model. Pentru rețelele vechi folosim [vocabularul extras din pachetul inițial](../../../models/editor/features-v1.json). Toate formele rămân disponibile în editor. Pentru rețelele noi vocabularul vine din catalogul nou.

| Variantă | Cereri rezolvate din 8.137 | Aranjări din 92 | Editări nesolicitate din 3.459 | Dialoguri reformulate din 128 |
|---|---:|---:|---:|---:|
| [Raport istoric](historical.json) | 7.244 / 7.031 | 8 / 9 | 3 / 0 | 83 / 74 |
| [Înainte de corecție, cu formele noi](current.json) | 7.195 / 7.017 | 8 / 9 | 30 / 3 | 86 / 72 |
| [Reantrenare integrală pe datele vechi](common.json) | 7.388 / 7.325 | 92 / 92 | 0 / 2 | 68 / 80 |
| [Ponderi pentru toate operațiile eligibile](adapter.json) | 7.304 / 7.185 | 92 / 92 | 30 / 3 | 87 / 72 |
| [Ponderi limitate la selecții](selection.json) | 7.280 / 7.119 | 92 / 92 | 30 / 3 | 87 / 72 |
| [Publicat, selecții și vocabular stabil](locked.json) | 7.329 / 7.133 | 92 / 92 | 3 / 0 | 84 / 74 |

În fiecare celulă ordinea este **wireVSS / toolVSS**. Aceleași seturi au fost consultate în diagnostic, deci rezultatele măsoară regresii. Sunt insuficiente pentru o estimare independentă a câștigului în conversație. Pe cererile cu mai mulți pași versiunea publicată obține 1.740 / 1.670 din 1.783. Nu am rulat din nou toolLLM pe cele 1.783.

Pe cele 360 de cereri suplimentare, cu greutăți pe 8 biți, wireVSS a trecut de la 7 la 355 de reușite, toolVSS de la 2 la 360. Pe 57, respectiv 60 dintre cele 60 de table au reușit toate cele șase ordini. Cele cinci erori wireVSS sunt selecții duplicate. Proba privește o singură construcție de frază și aranjarea în coloană. Pe GitHub Pages, cu Client, API și Cache, fiecare dintre cele două modele a trecut 6 din 6.

## Reproducere

Din rădăcina sop-wireVM, cu greutățile inițiale locale, setul comun editor-v1 și mediul indicat în [ghid](../README.md). Varianta de control reproduce catalogul public dinaintea corecției. Directorul extern păstrează apelurile individuale.

```sh
source experiments/diagram_dialogue/env.sh
N=experiments/editor
Q="$DR/references"
mkdir -p "$Q/current" "$Q/locked"
python "$N/order_check.py" "$Q/current" --measure --current --legacy
python "$N/order_only.py" "$Q/adapter"
python "$N/order_only.py" "$Q/selection" "$Q/adapter"
cp "$Q/selection/"*-order.json "$Q/locked/"
python "$N/order_check.py" "$Q/locked" --measure
python "$N/parity.py" && node "$N/parity.mjs"
node ../nlu-demo/tests/order-browser.mjs https://ml-circuits-research.github.io/nlu-demo/
```

La antrenarea integrală de control am folosit versiunile de catalog și de cititor de la `2b8c8cff`, cu numerotarea activă, aceleași 247.087 de cereri, șase treceri și alegerea după pierderea de dezvoltare. Cifrele din tabel folosesc greutățile de antrenare. Am verificat separat acordul Python și JavaScript la execuția a 200 de exemple, inclusiv refuzurile, pentru fiecare pachet comprimat.
