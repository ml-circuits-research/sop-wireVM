# Experimentele următoare

16 decembrie 2026, 12:45. Scris de sesiunea de review, la cererea proprietarului. Ordinea o hotărăște el.
`PLAN.md` rămâne al sesiunii de lucru: ce face acum și ce a măsurat. `review-feedback.md` ține regulile de lucru.
Aici stă numai ce urmează, în ce ordine și de ce.

## 1. Unde suntem

Ținta este un asistent mic, local, fără LLM în produs, care desenează diagrame la comandă și poartă o conversație, în
cazul general: formulări nevăzute și tooluri noi învățate din puține exemple.

Măsura este câte sarcini întregi se termină corect pe un test fixat înainte.

| Asistent | Sarcini întregi din 128 |
|---|---:|
| Program simplu | 0 |
| toolVSS, modelul de acum | 63 |
| Qwen4 local, neantrenat pe sarcină | 94 |

Modelul mixt (desen și conversație), publicat în demo la 12:00, nu are încă un scor.

## 2. O corectură

La 12:24 i-am spus proprietarului că un transformer peste fire nu a fost construit niciodată. Era greșit. wireVSS,
pointVSA și circuitVSS au straturi de atenție (`wirevm/vss.py`, `wirevm/point.py`, `wirevm/circuit.py`), iar wireVSS
are chiar câte o poziție pe fir. Ce nu s-a încercat este altceva, în patru puncte:

1. Au fost antrenate pentru conversație liberă, unde reușita nu se putea verifica. Pentru alegerea apelurilor de tool,
   unde reușita se verifică prin execuție, s-au folosit numai modele liniare.
2. Fiecare fir intra ca un punct fix, calculat, nu ca vectori învățați pentru tip, rol și valoare.
3. Legăturile dintre fire erau ascunse în punct. Atenția vedea doar ordinea.
4. Ieșirea era un punct de ghicit și apoi de decodat, nu o alegere între operații și între firele existente.

`docs/specs/DS/DS05-model.md` descrie modelul cu toate patru („M1”), îl numește „primul de încercat” și îl dă ca
neconstruit.

## 3. În lucru acum, hotărât de proprietar

Sesiunea de lucru generează mai multe date de antrenare, antrenează un LLM pe ele ca reper și antrenează toolVSS pe
aceleași date.

- **Ce trebuie să iasă:** un singur tabel, pe același test fixat înainte: toolVSS, LLM-ul antrenat, Qwen4 neantrenat.
- **Ce decide:** dacă LLM-ul antrenat pe aceleași date e mult peste toolVSS, piedica e modelul nostru (forma lui sau
  cunoașterea cuvintelor), nu datele. Dacă sunt aproape, piedica e în date sau în test.
- **Două condiții:** testul rămâne separat de datele noi, iar fiecare antrenare arată că s-a terminat. Până acum
  toate s-au oprit la limita de 45 de pași, fără această dovadă.

LLM-ul antrenat este numai reper. Nu intră în produs.

## 4. Ce urmează, în ordinea propusă

Fiecare experiment respectă regulile din `review-feedback.md`: sarcini întregi, test fixat înainte, așteptarea scrisă
dinainte, o singură încercare, apoi oprire pentru decizie.

### 4.1 Comenzile proprietarului, ca probă separată

- **Întrebarea:** cât rezolvă asistentul din ce îi scrie un om adevărat?
- **Ce se face:** proprietarul lucrează în demo și exportă conversația. Marchează ce a ieșit bine. Comenzile și
  desenele se păstrează ca probă. Nimic din ele nu intră la antrenare.
- **De ce întâi:** nu cere antrenare și e singura probă care nu vine dintr-un program sau dintr-un model.

### 4.2 wireVSS, forma nouă: transformer peste fire pentru alegerea apelului

- **Întrebarea:** dacă modelul învață singur la ce fire să se uite, trece de jumătate și se apropie de modelul mare?
- **Ce se construiește:** un element pe fir, cu vectori învățați pentru tip, rol, valoare și sursă. Legăturile dintre
  fire intră în atenție. La ieșire modelul alege operația, apoi câte un fir pentru fiecare parametru. Rezultatul
  toolului se întoarce ca fire și modelul continuă. Antrenat de la zero, sub 25 de milioane de parametri.
- **Ce refolosește:** blocurile de atenție din `wirevm/wirelm.py`, contractele toolurilor și aceleași drumuri
  verificate prin execuție pe care învață toolVSS.
- **Măsura:** același test, lângă toolVSS, LLM-ul antrenat și Qwen4.
- **Ce decide:** dacă diferența față de toolVSS e mai mare decât zgomotul testului, devine modelul produsului, iar
  toolVSS rămâne reper. Dacă nu, forma modelului nu e piedica și urmează 4.3.

### 4.3 Sensul cuvintelor, dintr-un set de date existent

- **Întrebarea:** câte eșecuri pe verbe și formulări nevăzute dispar dacă modelul află, pentru un cuvânt nou, de ce
  cuvinte cunoscute e aproape?
- **De ce:** la „rechristen” în loc de „rename” asistentul a ales de patru ori mărirea. Un cuvânt nevăzut nu se învață
  din exemple cu alte cuvinte. `DS05` spune același lucru: la un model mic, cunoașterea cuvintelor trebuie să stea în
  KB, ca fire.
- **Ce se construiește:** un dicționar public de sinonime și categorii (de exemplu WordNet), cu licența verificată,
  adus cu importatoarele din `tools/import` ca fire în KB. Un tool leagă verbul nou de verbele cunoscute apropiate.
  Fără LLM.
- **Măsura:** o familie de test cu verbe care chiar lipsesc din antrenare și nu se pot ghici din restul frazei, plus
  numărul mare.
- **Ce decide:** dacă ajută, intră în ambele modele. Dacă nu, rămâne varianta vectorilor de cuvinte învățați pe text
  simplu. Aceea cere o hotărâre a proprietarului, fiindcă sunt cunoștințe antrenate în altă parte.

### 4.4 Câte exemple economisesc firele

- **Întrebarea:** de câte ori mai puține exemple îi trebuie modelului cu fire față de același model cu cuvinte?
- **Ce se face:** același model din 4.2, o dată cu fire și legături, o dată cu cuvinte și poziții, la mai multe mărimi
  de date. Protocolul există în `experiments/service_dialogues/syntax.md`.
- **Stare:** cerută de proprietar azi-dimineață, scrisă de două ori, nerulată.

### 4.5 Un tool nou din puține exemple

- **Întrebarea:** câte exemple îi trebuie unei operații noi ca să meargă în sarcini întregi fără să le strice pe cele
  vechi?
- **Ce se face:** charturile intră ca tool nou, la 0, 5, 20 și 100 de exemple. Se folosește procedura existentă
  (`docs/specs/DS/DS29-teaching-a-twire.md`, `wirevm/teach/`), nu cod nou.

### 4.6 Legarea din context, pe rând

Fiecare pas adaugă un fel de sarcină în test și construiește ce lipsește.

1. Referiri la obiecte spuse mai devreme și corecturi („fă-l mai mare”, „nu, celălalt”). Proiectat în
   `docs/specs/DS/DS28-meaning.md`, neconstruit.
2. Cerințe relative („aceeași culoare ca API”, „puțin mai mare”, „între A și B”).
3. Mai multe schimbări într-un mesaj. Proiectat în `docs/specs/DS/DS24-decomposition.md`, neconstruit.
4. Preferințe care țin toată conversația („de acum încolo fă-le albastre”). `docs/specs/DS/DS11-context.md` are deja
   construită partea cu ce rămâne în vigoare.

### 4.7 A doua încercare când verificatorul respinge

Azi o editare respinsă de verificatorul vizual e doar anulată. Asistentul ar trebui să încerce alegerea următoare.
Bucla există pentru modelul vechi (`docs/specs/DS/DS10-thinking.md`).

### În paralel: cititoarele

Reparațiile rămân în soplang-nlu, pe lista existentă. Ultimele adăugate: 31 de citiri invalide și 41 de mesaje în care
un argument nu e separat ca valoare.

## 5. Lucruri propuse și lăsate nefăcute

| Ce | Unde era scris | Stare | Unde intră |
|---|---|---|---|
| Transformer peste fire pentru alegerea apelului | `DS05`, „primul de încercat” | neconstruit pentru tooluri | 4.2 |
| Sensul cuvintelor ca fire în KB | `DS05`, `DS06`; importatoare construite | neconectat | 4.3 |
| Reper: LLM antrenat pe aceleași date | `DS05` | în lucru acum | 3 |
| Tool nou din puține exemple | `DS29`, construit pe modelul vechi | nefolosit la desen | 4.5 |
| Pronume și legături între propoziții | `DS28` | propus, neconstruit | 4.6 |
| Descompunere în sub-scopuri | `DS24` | propus, neconstruit | 4.6 |
| Ce rămâne în vigoare într-o conversație | `DS11` | construit parțial, nefolosit la desen | 4.6 |
| A doua încercare după respingere | `DS10`, construit pe modelul vechi | nefolosit la desen | 4.7 |
| Câte exemple economisesc firele | cerută azi de proprietar | protocol scris, nerulat | 4.4 |
| Dovada că antrenarea s-a terminat | cerută azi | nefăcută | 3 |
| Proba cu comenzile proprietarului | `review-feedback.md` | nefăcută | 4.1 |

Văzute și lăsate deoparte, fiindcă nu servesc desenatorul acum: porțile de oprire G2–G4 din `DS07` (țin de etapa cu
probleme de aritmetică), documentele lungi și rezumatele (`DS20`), ordinea faptelor în timp.

## 6. Nume și arhivare

În repo sunt 140 de directoare de experimente și 38 de documente de proiectare. Propun să rămână două nume de model,
iar restul să fie arhivat.

**Rămân**

- **toolVSS:** modelul de acum, cel din demo. Devine reper dacă 4.2 îl depășește.
- **wireVSS:** numele trece la transformerul peste fire din 4.2. E aceeași idee, un element pe fir, făcută pentru
  tooluri. Versiunea veche, de conversație liberă, se arhivează.
- Cititoarele (spaCy-direct, rVSS, brainVSS) sunt ale soplang-nlu și nu se ating.

**Se arhivează**

- pointVSA, circuitVSS, searchVSS și wireVSS vechi. Conversația liberă a rămas nesigură la toate (`docs/specs/FS.md`,
  FS-29).
- Modelul M0 și experimentele lui.
- Linia cu rezervări: `service_dialogues`, `verified_actions`, `tool_examples` și experimentele pe SGD dinaintea lor.
- Arhivele vechi din `models/`, în afară de ce încarcă demo-ul.
- Ramura `claude/semantic-points-small-check` rămâne pe ramura ei, închisă.

**Cum**

- Un singur commit al sesiunii de lucru mută totul într-un director `archive/`. Istoricul Git nu se rescrie.
- În afara arhivei rămâne numai ce folosește modelul de acum. Testele hotărăsc: trebuie să treacă după mutare.
- `archive/README.md` are un rând pentru fiecare lucru arhivat: ce era, numărul care l-a închis, ce am învățat.
- Documentele de proiectare se reduc la setul scurt propus în `docs/specs/REVIEW-2026-12-15.md`, de pe ramura de mai
  sus.
- Dacă demo-ul public mai are modurile vechi, se scot când spune proprietarul.
- Kitul labyrinthVSS din `side-experiments/` e al proprietarului. El hotărăște.

Lista de arhivat o confirmă proprietarul înainte de mutare.
