# toolVSS · Desen prin conversație

[Rezultatul actual pe 128 de dialoguri noi](wording-report.md) · [Exemple actuale](wording-examples/)

## Pilot anterior

Pentru reproducerea pilotului folosiți [codul de la 0058cd5f](https://github.com/ml-circuits-research/sop-wireVM/tree/0058cd5f/experiments/diagram_dialogue). Între timp meniul și reprezentarea intrării s-au schimbat.

Am antrenat alegerea apelurilor din efectul lor asupra desenului, cu rVSS la intrare și un editor local care produce SVG.<br>
Modelul a terminat 96/96 de dialoguri controlate și 351/1.124 de dialoguri reconstruite cu ultima comandă din WebMeet.<br>
Oprim pilotul pentru review. Alegerea operației la formulări diferite este problema principală observată.

[Desene și conversații complete](examples/) · [Protocol](protocol.md) · [Scoruri](results.json) · [Diagnostic WebMeet](transfer-diagnostic.json) · [Date, apeluri și toate SVG-urile](https://github.com/ml-circuits-research/sop-llm-dataset/tree/df25389de15eb4bcef1225c4424ccac8a3a184b3/dataset/toolVSS/diagram-dialogue-v1) · [Model](../../models/toolVSS/drawing.zip)

## Ce a învățat

Două desene conțin Nova, Maple, Dune și Brook. La „Draw an arrow from the blue node to Brook.” modelul cere o căutare. În primul desen primește Dune și trasează săgeata. În al doilea primește Nova și Dune, întreabă „Which of these nodes do you mean? Nova or Dune?” și folosește răspunsul „I mean Nova.” Apoi mută capătul la Maple, iar când Maple devine Iris, păstrează legătura prin referința stabilă. [Ambele trasee](examples/README.md#un-singur-nod-albastru) sunt din test.

| Politică | Întregi din 96 | Standard din 48 | Variate din 48 | Ambele desene din 48 de perechi |
|---|---:|---:|---:|---:|
| Program lexical și inițializare toolVSS | 2 (2,1%) | 2 | 0 | 0 |
| Qwen4 local | 71 (74,0%) | 36 | 35 | 28 |
| toolVSS după 20 | 89 (92,7%) | 48 | 41 | 44 |
| toolVSS după 4.010 valide | 96 (100%) | 48 | 48 | 48 |
| Același model cu răspunsul căutării ascuns | 28 (29,2%) | 14 | 14 | 0 |

Diferența între lotul mare și cel mic este +7,29 puncte procentuale, cu interval de 95% de la +1,04 la +14,58. Diferența când modelul vede rezultatul căutării este +70,83 puncte, cu interval de la +60,42 la +81,25. Cele 10.000 de reeșantionări păstrează împreună cele patru rulări ale fiecăreia dintre cele 24 de familii. Cele 96 de dialoguri nu sunt observații independente. Intervențiile de diagnostic pe acest set nu pot îmbunătăți un rezultat de 96/96. Nicio redare a modelului mare nu a fost respinsă aici.

**Ce limitează concluzia.** Numele și textele de test diferă de cele de antrenare. Aceeași gramatică de sarcini produce ambele seturi. Există numai 212 mesaje distincte în test. Numărul de nume, prezența unei culori, ultima acțiune și tipul rezultatului restrâng puternic alegerea chiar fără înțelegere generală a textului. Întrebările sunt oferite de meniu. Clientul are câte un răspuns prestabilit și refuză întrebările neprevăzute. Qwen4 a primit instrucțiuni specifice desenării și a ales numere de opțiuni, fără demonstrații. Diferența dintre politici se referă strict la această probă. Testul nu măsoară separat efectul VSA, al sintaxei, naturalețea conversației sau transferul către tooluri noi.

## Ce a expus WebMeet

Numai ultima cerere provine din [WebMeet](https://github.com/ml-circuits-research/webmeet-dataset/tree/aa5035690bdcf85b6e7fd1122ed1bc55f5a618cb/syntax/train). Am citit textele din Git, fără scrieri în depozitul sursă. [Programul clientului](webmeet.py) recunoaște câteva forme explicite ca să poată construi un scop verificabil, independent de model. El pregătește obiectele și aceleași trei cereri anterioare. Toate cele 1.124 de rulări au ajuns la comanda originală. Acest eșantion de conveniență conține și text generat, inclusiv multe variații de politețe. Nu permite extrapolarea la WebMeet în ansamblu.

| Ultima schimbare | Desene întregi reușite | Procent |
|---|---:|---:|
| Culoare | 314/1.032 | 30,4% |
| Săgeată | 23/78 | 29,5% |
| Mărire | 6/6 | 100% |
| Redenumire | 5/5 | 100% |
| Grupare | 3/3 | 100% |
| Total | 351/1.124 | 31,2% |

Media cu pondere egală per tip este 72,0%. Ea dă 60% din pondere ultimelor trei categorii, cu numai 14 exemple împreună. Pentru decizie folosim rezultatele pe categorii și totalul. Diferența anticipată între culori și săgeți este mică.

**De ce ratează.** În 763 din cele 773 de eșecuri, modelul a ales operația greșită. Un cuvânt cu majusculă apărut după începutul mesajului poate deveni nume nou în meniu. În exemplele de instruire acest indiciu era util aproape întotdeauna. În WebMeet, modelul a ales „Thanks” drept nume în toate cele 423 de cereri terminate în „Thanks!” și „I” în alte 174. La „Please, connect API to Database. Thanks!” a grupat cele două obiecte sub numele Thanks. În 552 din 1.032 de cereri de culoare a ales redenumirea. Acestea sunt observații despre opțiunile produse și alese. Nu izolăm efectul cauzal al unui cuvânt prin comparație între cereri diferite.

[Diagnostic după test](inspect_transfer.py). Am refăcut fiecare dialog păstrând aceleași ponderi și schimbând câte o componentă. Operația corectă este luată din soluția privată, iar politica ordonează singură toate argumentele disponibile pentru operația aceea.

| Ajutor izolat | Rezolvări din 1.124 |
|---|---:|
| Fără ajutor | 351 |
| Doar operația corectă la editare | 1.101 (98,0%) |
| Doar argumentele corecte la operația potrivită | 351 |
| Doar alegerea obiectelor sau doar clarificarea | 351 |
| Limită teoretică dacă toate editările corecte respinse vizual s-ar reda corect | 361 |

Apelul corect era în meniu la toate cele 1.124 de cereri finale. Din 43 de respingeri vizuale, numai 10 ar fi rezolvat cererea dacă desenul ieșea valid. Restul propuneau și altă modificare. Ultimul rând este o limită calculată din stări, fără un al doilea motor de desenare. Niciuna dintre intervenții nu a devenit parte a modelului.

**Propunere pentru decizie.** Separăm ce este obiect sau valoare de restul mesajului prin exemple contrastive cu și fără formule de politețe și cu aceeași formulare aplicată mai multor tipuri de operații. Supravegherea vine din rezultatul executării. Păstrăm exemplele deja analizate pentru diagnostic și rezervăm înainte alte familii de formulări pentru evaluare. Nu am implementat această schimbare.

## Reproducere

Din rădăcina sop-wireVM, cu sop-llm-dataset alături, Python 3.12 și fontul DejaVu Sans. La măsurare am folosit NumPy 2.5.3, Pillow 13.0.0 și SciPy 1.18.1. SciPy este necesar doar la antrenare. Într-un mediu virtual cu dependențele instalate, setarea de mai jos selectează directoarele de lucru. Rularea de control folosește citirile rVSS arhivate și rezultatul Qwen4 arhivat.

```bash
source experiments/diagram_dialogue/env.sh
python "$DD/archive.py" restore
python "$DD/replay.py"
python "$DD/discover.py"
python "$DD/fit.py"
python "$DD/measure.py"
python "$DD/inspect_transfer.py"
python "$DD/examples.py"
```

Citirile inițiale provin de la rVSS, identificator local rvss-1494a483bc701735, soplang-nlu la ef6683f2. Pentru a citi din nou WebMeet se poate rula `python "$DD/webmeet.py"` cu ambele proiecte vecine. Pentru un reper nou, `python "$DD/reference.py"` necesită serviciul Qwen4-35B-A3B local pe portul 8090. Acesta a durat 209,4 secunde la prima măsurare. Reutilizează cache-ul cererilor publice. Măsurarea inițială este păstrată în arhiva publicată.

### Cum se execută o comandă proprie

Din același mediu, cu Node și soplang-nlu alături pentru textele noi. Programul creează un fișier nou, refuză să suprascrie alt desen la pornire și actualizează fișierul după fiecare răspuns. Deschide SVG-ul într-o filă și reîncarcă după editări.

```bash
python "$DD/draw.py" --trace "$DR/session.svg" Nova=blue Maple=orange Dune=blue Brook=green
```

Încearcă pe rând „Add a new node named Sky.”, „Draw an arrow from the blue node to Brook.”, „I mean Nova.”, „No, change the destination of that arrow to Maple.” și „Rename Maple to Iris.” Folosește engleza, nume de un cuvânt și o modificare per mesaj. O comandă în afara acestor limite poate produce o editare nedorită. Nu există încă protecție pentru conversații fără intenție de editare. Demo-ul public rămâne neschimbat.

## Ce conține modelul și ce se poate refolosi

- [Căutarea de instruire](discover.py) a examinat 4.096 de sarcini. La 86 am generat o corectură folosind numele unui obiect redenumit deja. Le-am păstrat ca excluse. Au rămas 15.060 de editări cerute și 3.032 de răspunsuri prevăzute la clarificări. Fiecare dintre cele 4.010 sarcini valide a fost reluată de la zero pe cel puțin un traseu întreg reușit. Editorul filtrează în memorie modificările incompatibile cu bugetul de o editare. Rutele păstrate execută apelurile reale, inclusiv desenare și verificare. Timpul căutării cu 8 procese a fost 2,19 secunde cu citirile deja disponibile.
- [Alegerea reutilizabilă](../../wirevm/tools/terminal_choice.py) primește o observație și alternativele publice. Vectorul VSA de 1.024 componente leagă prin înmulțire rolul de valoare, însumează și normalizează, apoi leagă rezultatul de acțiune. Un model liniar însumează scorul VSA, ponderi pentru asocieri discrete și priorul lexical public. Cele 3.354 de ponderi discrete și cele 1.024 pentru VSA dau 4.378 de coeficienți învățați. Modelul nu produce text, coordonate sau identificatori noi.
- [Adaptorul](../../wirevm/tools/drawing_policy.py) descrie sursele valorilor, ordinea mențiunilor, rolurile din circuit, numărul de obiecte găsite, întrebarea și ultima operație. [Meniul](../../wirevm/tools/drawing.py) și priorul au reguli scrise manual, inclusiv euristica majusculelor. Politica vede identificatori publici, etichete și tipuri. Culorile din starea inițială ajung la alegere prin căutare. Istoricul lung, conversația liberă și generarea liberă de planuri rămân în afara probei. Confirmările vin din codul editorului.
- La primul buget au fost 130 de situații și 2.855 de alternative. La al doilea au fost 25.179 de situații și 559.296 de alternative, cu 31.282 alegeri admise. Un drum poate avea mai multe alegeri admise. Antrenarea cu `python "$DD/fit.py"` a durat 0,3 și 7,5 secunde pe CPU, fără citire sau căutarea de instruire. Rularea mare a atins limita de 45 de iterații. Nu afirmăm convergența. [Arhiva de 44.098 de octeți](../../models/toolVSS/drawing.zip) conține ponderile, catalogul și contractele. Cititorul, fontul, editorul și codul Python se distribuie separat.

Verificări locale. `node tools/check-drawing-contract.mjs ../soplang-words-lib` a trecut 40 de verificări pentru 13 tipuri de apel. `python -m unittest discover -s tests -p 'test_*.py'` a trecut 387 de teste. `python experiments/e80_context_graph/verify_reader.py` a confirmat 1.000 de citiri identice. După restaurarea datelor, `python "$DD/replay.py"` a reprodus 96 și 1.124 de SVG-uri finale și verdicte identice, inclusiv eșecurile.
