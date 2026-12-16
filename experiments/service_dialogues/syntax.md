# Câte exemple economisesc firele când asistentul desenează?

**Comparație amânată până la decizia proprietarului.** Aceasta este adaptarea [protocolului inițial](https://github.com/ml-circuits-research/sop-wireVM/blob/45128b36787c3eeec1908797d28bab34e0bbd4e1/experiments/service_dialogues/syntax.md) la [editorul de diagrame](../../PLAN.md). Nu mai folosim serviciile SGD. Păstrăm întrebarea despre cantitatea de date necesară pentru a învăța rolurile argumentelor.

## Aceeași cerere cu relațiile schimbate

Pornim din același desen. Perechea „leagă API de Cache” și „leagă Cache de API” cere săgeți opuse. O altă pereche păstrează ordinea numelor și inversează direcția prin formulare. Într-o a treia pereche schimbăm numai obiectul căruia i se atribuie fiecare culoare. Cerem și aceeași modificare în formulări diferite. Exemplele din acest document ilustrează construcția și rămân în afara testului.

Fiecare pereche conține două dialoguri complete, cu pași care depind de rezultatele anterioare și cel puțin o clarificare sau o corectură. Ținta fiecărei cereri este o transformare a desenului, calculată independent de codul toolului. În dialoguri incomplete, clientul păstrează local ce nu a dezvăluit. Când răspunde, ambele variante primesc numai propriul istoric. Separăm pierderea la citire, pierderea din lista de candidați, legarea rolurilor, alegerea pasului următor, execuția și desenarea.

## Un singur comutator

- Aceleași nume vizibile, ordine, cuvinte, poziții, istoric, întrebare deschisă, rezultate și contracte în ambele variante. Aceleași valori candidate, fără filtrare pe baza sintaxei. Păstrăm inclusiv cuvintele care lipsesc din citire.
- Cu sintaxă adăugăm tipul firului, cheile, aparițiile repetate și referințele orientate. În cealaltă variantă mascăm numai aceste informații. Verificăm că modificarea circuitului mascat cu textul fix nu schimbă intrarea sau predicția. Cititorul este soplang-nlu.
- Aceeași arhitectură, număr de parametri, inițializări pereche, ordine a datelor, optimizator și buget de actualizări. Toate asocierile învățate se refac în bugetul respectiv. Clientul de probă poate folosi Qwen4 pentru variante de formulare ținute separat. Nu folosim un LLM profesor sau arbitru.

## Separare, bugete și rezultat

Un scop de antrenare include starea inițială, cererile și efectul final al întregului dialog. Toate derivatele, inversările și reformulările unei familii rămân în aceeași împărțire. Publicăm separat teste cu nume noi, formulări noi, compoziții noi și desene diferite. Verificăm dacă structura desenului singură dezvăluie acțiunea. Cererile scrise de proprietar în demo nu se folosesc pentru antrenare, selecție sau calibrare.

Bugete propuse pentru curba generală de învățare, cu trei inițializări pereche, sunt 128, 512, 2.048, 8.192 și cel mult 32.768 de scopuri distincte. Numărăm și replicile, circuitele, firele și timpul real. Pentru instalarea unui tool complet nou comparăm separat 0, 5, 20 și 100 de demonstrații verificate, păstrând aceleași cereri de evaluare. Fixăm bugetele și împărțirile înainte de rulare.

Măsura principală rămâne procentul de sarcini întregi rezolvate corect, cu SVG valid. Ca diagnostic, o pereche reușește dacă ambele dialoguri produc rezultatul dorit, păstrează restul desenului și trec verificarea SVG. Fiecare familie de operații are aceeași pondere. Numărăm și apelurile greșite, abținerile cu soluție disponibilă, întrebările nejustificate și dialogurile rezolvate integral. Pentru fiecare nivel atins cu sintaxă la 128 și 512 de scopuri căutăm primul buget observat la care varianta pe cuvinte îl atinge. Raportăm intervalul dintre bugetele vecine și incertitudinea de 95% prin reeșantionarea familiilor de scopuri, fără extrapolare. Dacă rezultatele sunt neconcludente o spunem explicit.
