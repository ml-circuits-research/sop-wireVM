# Coordonatele unui labirint parțial observabil

Poți să te întorci în același loc și să fii mai aproape de ieșire. Ai aflat ceva pe drum. Pentru a descrie asta avem nevoie să reprezentăm separat poziția fizică, informația pe care o avem despre ea și ce a mai rămas de realizat.

## Cum măsurăm distanța

Să presupunem că ești într-una din două intersecții identice. În prima, libertatea e la un pas spre stânga. În a doua, la un pas spre dreapta. O alegere greșită te blochează definitiv. Poți merge până la un reper și apoi înapoi. Cele două intersecții au repere distincte.

| Ce poți deduce | Ce vezi acum | Poziții fizice încă posibile | Numărul minim de pași care garantează ieșirea |
|---|---|---|---:|
| Tocmai ai intrat | Intersecție | A sau B | 3 |
| Ai văzut reperul din A | Reperul din A | Lângă A | 2 |
| Ai revenit dinspre acel reper | Intersecție | A | 1 |
| Ai revenit dinspre celălalt reper | Intersecție | B | 1 |

Ultimele două rânduri cer mișcări opuse. Dacă proiectăm numai ceea ce se vede acum, ambele situații au aceleași coordonate. Orice decizie deterministă care folosește doar aceste coordonate va fi greșită cel puțin într-una dintre ele. Dacă reperele devin identice, nicio strategie nu mai garantează ieșirea.

Pentru a reprezenta mai multe ținte, fiecare poziție posibilă păstrează și lista regiunilor pe care acel traseu încă trebuie să le atingă. Dacă trecerea prin A este suficientă **sau** trecerea prin B este suficientă, definim o singură regiune care le cuprinde pe ambele. Dacă trebuie vizitate **și** A **și** B, definim două regiuni. Dacă o ramură a ajuns doar la A și alta doar la B, niciuna nu a terminat. A amesteca informațiile lor ar fabrica o reușită.

[Algoritmul pe graf](../../wirevm/tools/navigation.py) lucrează cu ansamblul B al pozițiilor și obligațiilor încă posibile. O acțiune e sigură dacă e disponibilă în fiecare posibilitate. După acțiune păstrăm toți succesorii compatibili cu observația efectivă. Fiecare mișcare costă un pas. Am ales garanția în cel mai defavorabil caz deoarece nu cunoaștem probabilitățile.

```
D(B) = 0                                      când toate obligațiile au fost satisfăcute
D(B) = 1 + min_a max_o D(actualizare(B,a,o))  pentru celelalte poziții rezolvabile
```

Calculul pornește de la ieșiri și extinde regiunile din care se poate termina în unul, doi sau mai mulți pași. O acțiune devine utilizabilă numai după ce fiecare rezultat posibil al ei are o continuare sigură. Un ciclu care permite amânarea la nesfârșit are distanță infinită dacă nu există altă cale garantată. O întrerupere din lipsă de resurse produce o eroare separată. Distanța până la o țintă este direcțională. Nu presupunem că e distanța euclidiană dintre vectori.

## De unde vin axele

[Construcția coordonatelor](../../wirevm/tools/predictive_coordinates.py) primește mișcările și observațiile posibile și criteriul de sosire. Nu primește drumul, distanțele sau mișcările optime. O axă este răspunsul la o întrebare binară despre viitor. Putem observa o anumită succesiune de repere dacă încercăm o anumită succesiune de mișcări? Putem ajunge la țintă urmând acea succesiune și obținând acele observații?

1. Pornim de la testul mereu adevărat și cel care spune dacă toate obligațiile sunt satisfăcute.
2. Pentru fiecare test păstrat, adăugăm în fața lui câte o pereche posibilă de acțiune și observație. Testul nou e fals dacă perechea este imposibilă, altfel ia valoarea testului anterior în poziția următoare.
3. Păstrăm o coordonată nouă numai când coloana de răspunsuri pe toate pozițiile nu poate fi obținută prin XOR din coloanele existente. Repetăm până la închidere.

Aplicarea unei perechi de acțiune și observație la un test distribuie peste XOR. Prin inducție, la închidere orice test finit de acest fel este reprezentabil. Dacă sunt N poziții, putem adăuga cel mult N coloane independente. Numărul d de coloane este rangul familiei de teste peste corpul cu două elemente. Este dimensiunea minimă **în acest model liniar binar**. Nu e numărul minim de biți pentru a numerota pozițiile. Nu presupunem că d rămâne mic pe hărți mari.

Pentru fiecare pereche e obținem o matrice binară. Un singur produs face actualizarea

```
z_următor = M_e z_curent   (modulo 2)
```

O pereche imposibilă produce vectorul zero. O actualizare posibilă păstrează prima componentă egală cu 1. Două poziții cu același vector au același statut de sosire, admit aceleași perechi și ajung din nou la vectori egali după fiecare pereche. Astfel, straturile de distanță se reconstruiesc direct în spațiul vectorilor. Egalitatea coordonatelor are un înțeles verificabil. Similaritatea aproximativă între vectori nu oferă aceeași garanție.

## Ce am verificat și ce rămâne deschis

Comanda de verificare se rulează din rădăcina proiectului cu Python 3 și NumPy.

```sh
PYTHONPATH=. python -m unittest discover -s experiments/navigation -p 'test_*.py'
```

[Testul geometriei](test_geometry.py) și [testul coordonatelor](test_coordinates.py) parcurg toate cele 729 de funcții de deplasare deterministe cu trei poziții etichetate și două acțiuni totale. Pentru fiecare folosesc cele două partiții de observații compatibile cu primele două poziții inițial indistincte și toate cele șapte regiuni țintă nevide. Sunt 10.206 configurații matematice. Testele compară toate mișcările și observațiile posibile, distanțele, inclusiv infinitul, și toate opțiunile optime. O a doua verificare caută independent politici compatibile pe orizonturi de zero, unul și doi pași. Verificăm separat incertitudinea mișcărilor, mai multe obligații, ciclurile, pierderea unui reper și limita de resurse. Acestea sunt verificări de algoritm.

Harta completă și regiunile țintă sunt **date**. Coordonatele depind de criteriul de sosire. Nu am învățat o hartă universală din conversații. Nu putem trata o tranziție neobservată drept zid. La o hartă incompletă trebuie distinse imposibilitatea demonstrată și lipsa de date. Pentru a susține ipoteza mai puternică din [DS38](../../docs/specs/DS/DS38-predictive-navigation.md), trebuie ca observațiile să permită reconstruirea unor coordonate care prezic efectele unor acțiuni în situații care nu au fost folosite la construcție.
