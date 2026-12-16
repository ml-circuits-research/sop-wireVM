# Câte exemple de instruire economisește sintaxa?

Propunere pentru decizie. Nicio antrenare pornită. Întrebarea este cât de repede învață același model să lege fiecare valoare de câmpul corect când apar mai multe valori de același tip, în servicii și formulări noi.

## O singură diferență

Același cod construiește un tensor cu aceleași poziții, cuvinte, ordine, vorbitor, istoric vizibil, întrebări proprii și descrieri de operații. Cuvintele originale sunt prezente inclusiv la o citire eșuată. Un singur comutator păstrează sau maschează tipul firului, cheia, subcheile, aparițiile repetate și muchiile orientate către alte fire. Valorile literale au aceleași poziții și identități în ambele intrări. Păstrăm dimensiunile și numărul total de parametri. Controlăm automat că, după mascare, schimbarea circuitului nu modifică intrarea sau rezultatul. Nu folosim un filtru de candidați derivat din sintaxă în brațul pe cuvinte.

O singură rețea mică, inițializată de la zero, estimează metoda, dacă fiecare câmp are suport și care fragment îl susține. Ambele variante văd toate fragmentele permise de aceeași limită de lungime, aceleași opțiuni pentru necunoscut și aceleași conversii de nume, date și numere. Niciun dicționar construit din cazurile de test. Fiecare asociere învățată se recalculează pe bugetul curent. În testul de execuție folosim aceeași regulă de cerere și același serviciu în ambele variante.

## Date și separare

- Folosim cele 16.142 de conversații SGD train drept sursă de scopuri. Selectăm numai operații care pot fi reproduse. Clientul programat produce manifestul de experiențe distincte prin combinații verificate și păstrează sursa fiecărui câmp. O întrebare legitimă poate avea mai multe răspunsuri. Un câmp ascuns este necunoscut până la divulgare. Etichetele rezultă din faptele declarate și din execuție, fără profesor, note umane sau replici viitoare.
- Înainte de antrenare publicăm serviciile, numărul eligibil, amprentele și împărțirile. Grupăm după sursă, scop și familie de reformulări. Alegem pe dezvoltare, apoi măsurăm o dată pe servicii și formulări ținute deoparte. Păstrăm și formulări originale SGD. Flights_4 rămâne diagnostic. Separăm lipsa completă a unui serviciu la instruire de adaptarea cu puține demonstrații ale acelui serviciu pe alte scopuri.
- Cazurile principale conțin cel puțin două valori comparabile, cu roluri schimbabile. Includem ordine inversată, valori oferite înainte de întrebare, răspunsuri în propoziții și corecturi. Pentru fiecare pereche schimbăm doar rolurile și cerem ambele legări corecte. Pe lângă transferul fără exemple din serviciul nou măsurăm adaptarea la 5, 20 și 100 de scopuri independente.

## Măsură și cost

Bugete cumulative propuse de 128, 512, 2.048, 8.192 și întregul lot fezabil al clientului, plafon inițial de 32.768 de scopuri distincte. Dacă nu avem suficiente cazuri, publicăm numărul real și eliminăm dublurile. Câte trei inițializări pereche, aceleași loturi, ordine, optimizator, oprire și actualizări per pereche. Fixăm pe dezvoltare un buget comun de actualizări suficient pentru ambele variante. Păstrăm curbele de învățare.

Măsura principală este procentul de perechi cu toate rolurile și valorile corecte, cu aceeași pondere pentru fiecare serviciu. Pentru fiecare nivel obținut cu sintaxă la 128 și 512 de exemple căutăm primul buget măsurat pe cuvinte care îl atinge. Raportăm intervalul dintre bugetele vecine, fără extrapolare. Dacă nivelul rămâne neatins raportăm limita observată. Dacă estimările se suprapun, rezultatul poate fi neconcludent. Calculăm intervale de 95% prin reeșantionare pereche a serviciilor și scopurilor. Separat măsurăm cereri rezolvate, apeluri greșite, întrebări redundante și cazuri în care o soluție disponibilă a fost abandonată.

**Costul comparației de bază** este un singur lot partajat, până la 30 de antrenări mici, dintre care 15 pentru controlul pe cuvinte. Trebuie construite proiecția comună, comutatorul și testul de izolare. Adaptarea are separat până la 90 ajustări scurte pe serviciu dacă o aplicăm la toate bugetele. Ca ordin de mărime, [o instruire anterioară a legării](../trajectory/binder.json) a durat 36,36 s. La acel ritm ipotetic ar fi 18 minute pentru 30 de rulări. Arhitectura nouă, pregătirea, adaptarea și evaluarea nu au fost cronometrate. Citirea rVSS existentă se refolosește numai la aceeași versiune. Nu generăm mii de replici cu Qwen pentru această comparație.
