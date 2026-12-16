# Se poate deduce o hartă înainte să știm destinația?

## Protocol fixat înainte de măsurare

Ipoteza testabilă este că putem identifica locuri prin efectele deplasărilor din ele, apoi folosi aceleași locuri pentru o destinație primită ulterior. O reușită în acest experiment ar privi un spațiu discret, determinist, cu origine reproductibilă. Nu presupunem o distanță euclidiană, o semantică a limbajului sau o distribuție a intențiilor.

1. Construim 128 de hărți ascunse. Fiecare are 64 de puncte, două mișcări date de permutări aleatoare independente, patru semnale publice echiprobabile pe mulțimea punctelor. Punctul i are semnalul i modulo 4. Pornim din 0. Regenerăm permutările până când toate punctele sunt accesibile. Generatorul folosește random.Random cu șirurile maze-v1:map:i, maze-v1:walk:i și maze-v1:goal:i pentru hărți, deplasări și destinații, cu i de la zero.
2. La fiecare hartă înregistrăm 16 plimbări aleatoare de câte 256 de mișcări din origine. Comparăm primele 1, 4 și 16 plimbări. Observăm numai mișcările și semnalele. Căutăm prima discrepanță de pe fiecare plimbare, o alegem pe cea mai scurtă, cu departajare în ordinea înregistrării. Fiecare volum pornește de la zero.
3. Încercăm reconstrucția cu același algoritm în două regimuri. Înregistrările singure permit numai consultarea prefixelor observate. O cerere fără răspuns întrerupe această metodă, fără a demonstra că nicio alta nu ar putea folosi datele. În regimul activ putem relua din origine secvențe alese de algoritm și primi semnalul final. Numărăm separat apelurile suplimentare și suma lungimilor lor. Limită de 50.000 de interogări distincte pe hartă. Niciun verificator care știe harta nu dă exemple în această fază.
4. După înghețarea hărților verificăm dacă pentru **orice** secvență finită de mișcări din origine semnalele prezise sunt corecte, prin parcurgerea produsului dintre harta dedusă și cea reală. Raportăm câte hărți trec. Echivalența observațională permite contopirea unor puncte.
5. Grupăm hărțile consecutive în 64 de perechi. Sunt disponibile ambele reconstrucții active, dar rămâne ascunsă alegerea hărții reale. Scopul, furnizat separat pe pereche, este vizitarea în ordine a zece semnale, fiecare ales uniform dintre cele trei diferite de precedentul, pornind de la 0. Se permit vizite intermediare. Calculăm ultima dată garantată de sosire cu hărțile adevărate. Verificăm execuția pe ambele hărți folosind doar predicțiile reconstrucțiilor și semnalele primite. La egalitate alegem mișcarea cu indicele mai mic. O contradicție sau lipsa unei soluții înseamnă eșec. Raportăm separat câte perechi ating optimul și câte îl ating pe drumuri noi în ambele execuții. Un drum nou din origine nu este prefixul unei plimbări sau al unei interogări din harta respectivă.
6. Pe hărțile reale verificăm exhaustiv la același termen dacă este suficient un șir fix de mișcări, apoi dacă este suficient să vezi semnalul curent, momentul și numărul de repere deja atinse. Ambele comparații cunosc ambele hărți și ținta. Ultima comparație poate folosi progresul ca memorie. Numărăm unde orientarea schimbă rezultatul și unde se cere păstrarea de informație în plus. Nu alegem cazurile după rezultat.

Fără reglaj după măsurare. Aceste controale separă recunoașterea locului, valoarea observației și valoarea memoriei. Nu comparăm performanța la același buget de explorare. Modelul activ are acces mai bogat la mediu.

## Rezultate

Am păstrat [măsurătorile pentru fiecare pereche](reconstruction.json). O pereche are două hărți posibile care arată la fel la intrare. Cerem atingerea ultimului reper în ambele lumi în cel mult atâția pași câți îi trebuie unui planificator care cunoaște ambele hărți, dar are aceeași incertitudine la pornire.

| Informația permisă la alegerea mișcării | Perechi rezolvabile la termen, din 64 |
|---|---:|
| Doar timpul, deci un șir fix de mișcări | 2 |
| Timpul, semnalul curent și numărul de repere atinse, cu hărți exacte | 47 |
| Pozițiile compatibile cu ce am văzut pe drum, cu hărțile învățate activ | 64 |

În **17 perechi** este strict necesară o distincție din trecut în plus față de aceste trei coordonate curente. Pentru fiecare moment, avem cel mult două execuții. Dacă observațiile admise coincid, mișcările trebuie să coincidă. Căutăm exhaustiv dacă se poate respecta această constrângere până la termen. Tăiem doar ramurile pe care nici cunoașterea perfectă a poziției nu ar permite sosirea la timp. Dacă ambele lumi satisfac scopul mai devreme, putem opri. Obligația rămâne satisfăcută după ultima vizită.

**Câtă memorie demonstrează asta?** Exact un bit suplimentar în acele perechi, dacă putem pregăti în avans o regulă pentru fiecare moment pe fiecare pereche și țintă. Până la primul semnal diferit, traseul de decizie este comun. După aceea un singur bit spune care din cele două ramuri a fost urmată. Cu timpul și acel bit putem executa cele două continuări determinate în avans. Cei 17 martori arată că zero biți suplimentari nu ajung în aceste condiții. Stocarea regulilor și a hărților este separată. Nu rezultă de aici că orice dialog are nevoie de un singur bit, că este necesară căutarea în timpul rulării sau că reprezentarea găsită este cea mai economică.

### Ce a costat învățarea hărții

| Plimbări înregistrate per hartă | Hărți observațional exacte, din 128 | Reluări suplimentare, total | Mișcări suplimentare, total | Perechi optime pe drumuri noi, din 64 |
|---:|---:|---:|---:|---:|
| 1 | 125 | 65.982 | 540.536 | 64 |
| 4 | 128 | 61.796 | 501.713 | 64 |
| 16 | 128 | 54.293 | 445.821 | 64 |

Cu patru plimbări a fost nevoie, în medie, de circa 483 de reluări suplimentare din origine pe hartă. Observația finală a fiecărei reluări este exactă. În **regimul strict pasiv** metoda a cerut o observație absentă în toate cele 128 de hărți la toate cele trei volume și s-a oprit fără hartă. Această limită privește metoda. Nu am stabilit cât poate deduce un alt algoritm din aceleași plimbări.

Chiar la primul volum, cele trei hărți inexacte nu au împiedicat atingerea optimului pe destinațiile extrase. Rezolvarea unei ținte poate ascunde o geometrie greșită în restul spațiului. Verificarea pe toate continuările este mai puternică. Un drum nou poate combina porțiuni deja observate. Nicio hartă nouă nu a fost rezolvată fără explorarea ei.

### Cum apar coordonatele

Pentru o cale de acces p și o continuare s, măsurăm semnalul final după p urmat de s. Vectorul de semnale pentru continuările încercate formează coordonatele provizorii ale lui p. O predicție infirmată de o plimbare ne indică o continuare care desparte două poziții confundate. O adăugăm ca axă și recalculăm harta. Axele sunt categorice și preced alegerea țintei. În timpul orientării, ținta contribuie cu o coordonată separată de progres. [Coordonatele liniare binare](geometry.md) sunt o construcție ulterioară posibilă, nefolosită în scorurile de aici.

[Implementarea](../../wirevm/tools/learn_map.py) adaptează idei din [învățarea activă a automatelor, Angluin](https://people.eecs.berkeley.edu/~dawnsong/teaching/s10/papers/angluin87.pdf) și [analiza contraexemplelor, Rivest și Schapire](https://people.csail.mit.edu/rivest/pubs/RS93a.pdf). La măsurare, numai o contradicție cu o plimbare deja înregistrată poate declanșa o nouă axă. Identificarea ei poate cere reluări active. Verificatorul cu acces la ambele hărți intervine abia la evaluare. În [testele unitare](test_learn_map.py) folosim separat și un profesor cu acces complet, declarat explicit. [Verificarea independentă a celor trei condiții de observare](test_reconstruct.py) enumeră toate șirurile pe orizonturi de până la patru pași, pe alte perechi.

### Legătura cu dialogul

O operație fără efecte externe se poate relua pe o copie a stării. Pentru acest tip de spațiu merită să măsurăm ce istorii arată la fel acum și permit consecințe diferite. Replica viitoare a unui om este incertă. Nu putem obține toate acele continuări prin reluarea unei înregistrări. O altă limită esențială este că știm deja ce semnal constituie atingerea unui reper. A deduce din circuite ce repere urmărește utilizatorul și care distincții din trecut le modifică rămâne problema centrală. Nicio măsurătoare de aici nu e o măsurătoare de calitate a conversației.

### Reproducere

Comenzile rulează din rădăcina proiectului. Protocolul de până la secțiunea de rezultate a avut amprenta SHA-256 `edc998a59bee75253f9520dd03bce5c98b860277c28404157aba97bba4ec1245` înainte de prima rulare, fără linia goală de separare. [Programul](reconstruct.py) scrie [rezultatul](reconstruction.json). Două rulări cu ordini de dispersie Python diferite au produs amprenta SHA-256 `d897b6974b75f1bafb8520e7117630d4fed9aa496f53feb0f9a08906718ed03f`.

```sh
export PYTHONPATH=.
python -m unittest discover -s experiments/navigation -p 'test_*.py'
python experiments/navigation/reconstruct.py
sha256sum experiments/navigation/reconstruction.json
```
