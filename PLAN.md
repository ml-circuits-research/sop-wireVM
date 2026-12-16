# toolVSS · De la cererea omului la un rezultat verificabil

## Starea curentă pe 16 decembrie

Vrem ca omul să primească o informație verificabilă, cu întrebări firești numai pentru ce lipsește. [Rezultate, conversații, limite și comenzi](experiments/verified_actions/README.md) · [Date pentru verificare](https://github.com/ml-circuits-research/sop-llm-dataset/blob/94adbe5d/dataset/toolVSS/VERIFIED-ACTIONS.md)

Pe 1.493 de cereri pentru servicii absente din antrenare, învățarea din efectul imediat al acțiunilor reduce întrebările repetate de la 19,0% la 6,4% și apelurile greșite de la 6,6% la 3,8%. Rezolvările curate cresc de la 19,3% la 21,1%, IC 95% pentru diferență între −0,40 și +4,02 puncte. Insuficient pentru lansare. Filtrul inițial reduce activările de serviciu pe 5.000 de replici sociale de la 635 la 13, dar costă 8 rezolvări. Păstrăm filtrul în cercetare. Am invalidat primele rezultate din cauza amestecării surselor între sesiuni și am refăcut întregul calcul cu izolare și verificarea constrângerilor.

**Unde se pierde dialogul.** În 558 din 1.205 cereri incomplete asistentul s-a oprit când avea o întrebare utilă disponibilă. Afișarea directă a potrivirilor cu descrierile contractelor pierde 45 de rezolvări față de scorul simplu pe cele 957 de cereri din servicii absente și la dezvoltare. Oprim varianta. Lectura oarbă cu Qwen4 nu confirmă naturalețea. În 28 din 64 de perechi verdictul se schimbă când schimbăm ordinea. Întrebările generate din identificatorii câmpurilor sunt vizibil stângace.

**Ce facem în continuare.** [Când instalăm un tool, ajută 5 sau 20 de exemple de utilizare?](experiments/tool_examples/protocol.md) Măsurăm reușita întregii cereri, cu protecție împotriva repetării exemplelor. Separat, formularea trebuie să transmită corect ce cere sau oferă instrumentul, inclusiv unitățile disponibile. Demo-ul rămâne neschimbat.

## Primul pas încheiat pe 16 decembrie

[Rezultate și conversații](experiments/service_dialogues/README.md) · [Feedbackul care a autorizat primul pas](review-feedback.md#1-acordul) · [Protocolul comparației cu și fără sintaxă](experiments/service_dialogues/syntax.md)

Am ales Flights_4, un serviciu absent din antrenare. În 50 din 96 de cereri complete standard, toolVSS avea o variantă corectă și s-a oprit imediat. Am executat separat variantele pentru verificare. În toate cele 15 reușite din acel grup a cerut din nou informații cunoscute. Un serviciu și un client cooperant nu stabilesc calitatea conversației generale. Qwen4 a formulat cereri și a jucat separat rolul de asistent de comparație. Nu a dat note.

**Decizia după pilot.** Verificăm pe dialogurile salvate unde răspunsul devine nepotrivit, prin lectură oarbă de către un model local, separat de verificarea rezultatului. Apoi să izolăm de ce este abandonată o operație deja disponibilă. Comparația pentru economia de exemple rămâne pregătită ca protocol. Reparațiile cititoarelor se verifică în soplang-nlu pe loturi fixe cu versiuni noi. Demo-ul rămâne neschimbat.

## 1. Scopul

Vrem un asistent mic, local, care află ce dorește omul, folosește instrumentele potrivite și îi comunică rezultatul corect. Trebuie să poată purta și o conversație simplă și să poată învăța un serviciu nou din puține exemple. În produs nu rulează niciun LLM.

**Unitatea de succes este cererea rezolvată integral.** Dacă omul cere o informație, faptul că programul a găsit-o și a păstrat-o pentru sine înseamnă că sarcina a rămas neterminată. Dacă cere o modificare, verificăm ce s-a schimbat efectiv și dacă omul a aprobat exact acea modificare. Două trasee diferite pot reuși.

Planul meu anterior se putea încheia cu un evaluator mai permisiv, fără ca asistentul să rezolve vreo cerere în plus. [Pe aceleași 4.201 de istorice](experiments/question_budget/README.md), schimbarea evaluării a recunoscut încă 84 de prime apeluri. Programul era același. Păstrăm ideea de a învăța din efectul unei alegeri și o legăm de rezultatul final.

**Pariul meu pentru toolVSS.** Putem separa înțelegerea cererii de executarea ei. Modelul mic ține o reprezentare revizuibilă a rezultatului dorit, a informațiilor aflate și a întrebărilor rămase. Pentru fiecare valoare păstrează cine a spus-o, în ce replică și ce a înlocuit. Contractele arată ce operații se pot face. Modelul decide dacă mai are nevoie de informații, ce operație să aleagă și ce să comunice după rezultat. Primul lucru pe care vreau să îl aflu este dacă asistentul actual reușește asta atunci când omul i-a spus tot din prima.

## 2. Mediul în care putem verifica asta

| Parte | Ce face | Ce poate vedea toolVSS |
|---|---|---|
| Scopul privat | Precizează ce rezultat acceptă omul, constrângerile, informațiile cerute și, când există, preferințele. Îl construim din exemple de antrenare sau din combinații valide ale schemelor și valorilor. | Doar ce a comunicat interlocutorul. |
| Serviciul executabil | Primește apelurile alese de asistent. Consultă datele, aplică modificări într-o copie izolată și înregistrează efectele. Verificăm comportamentul pe apeluri cu rezultat cunoscut. | Contractul public și rezultatele propriilor apeluri. |
| Utilizatorul simulat | Cunoaște scopul, răspunde la întrebarea efectivă, poate alege, confirma sau corecta. Programul completează o formulare locală și păstrează privat ce a transmis și unde. | Textul replicii, citit prin soplang-nlu. Fișa rămâne privată. |
| Arbitrul | Un program independent compară scopul cu efectele înregistrate, acordul primit și informația transmisă omului. Poate accepta orice rezultat care satisface cererea. | În timpul testului nu oferă indicii, corecții sau soluția. |

La început, utilizatorul simulat vede și actul structurat al asistentului pentru a putea răspunde chiar când textul acestuia e stângaci. Raportăm separat dacă textul transmis chiar exprimă actul. O intenție internă corectă cu text greșit nu primește credit pentru informarea omului.

Verificăm automat dacă replica și fișa corespund, inclusiv cine a spus ce, negația, valoarea corectată și ce informații avea voie interlocutorul să divulge. Reîncercările și formulările de rezervă se numără. Măsurăm pe întrebări din SGD cât de des simulatorul comunică aceleași câmpuri și valori ca replica înregistrată. Păstrăm distinct erorile simulatorului.

Păstrăm dialogurile și fișele generate, marcate ca atare, în `sop-llm-dataset`, în CSV-uri comprimate de cel mult 1.000 de linii, cu manifeste și amprente.

### Câtă inteligență cer simulatorului

Folosesc **Qwen4-35B-A3B Q4_K_M** local pentru formulările clientului și, separat, ca reper de evaluare. Nu generează date de instruire pentru asistent. Cunoașterea și replicile sociale provin din sursele existente. Fiecare informație livrată trebuie să poată fi urmărită până la sursă.

Aș da programului care simulează utilizatorul responsabilitatea de a ține minte scopul și de a verifica ce oferte sunt acceptabile. LLM-ul are libertate de exprimare în aceste limite. Îi cer să poată spune același lucru în mai multe feluri, să urmărească o referință, să exprime o corectură și să refuze o ofertă incompatibilă. Nu îi cer să rezolve sarcina în locul asistentului. Un simulator care repară singur întrebările greșite ale asistentului ar face testul prea ușor.

Înainte de a folosi replicile la învățare, verificăm fidelitatea lor față de intenția simulată pe dialoguri separate. Păstrăm separat testul în care interlocutorul primește doar textul vizibil omului. Dacă versiunea cu actul structurat reușește și cea doar cu text eșuează, știm că trebuie investigată exprimarea. Dacă simulatorul se contrazice, măsurăm întâi problema lui.

### Ce facem cu datele pe care le avem

| Sursă | Utilizare și limită |
|---|---|
| [Schema-Guided Dialogue și datele despre apeluri](https://github.com/ml-circuits-research/sop-llm-dataset/blob/main/dataset/toolVSS/DISCOURSE.md) | Sunt baza primei etape. Luăm contracte, cereri, valori, rezultate și exemple de corecturi. Un apel final este o dovadă despre un scop posibil. Verificăm că reflectă ultima cerere a omului. |
| [Replici scurte din SGD](https://github.com/ml-circuits-research/sop-llm-dataset/blob/main/dataset/toolVSS/SHORT-MOVES.md) și datele de memorie | Verificăm dacă „da”, „nu”, o alegere sau o rectificare sunt legate de întrebarea potrivită și de vorbitorul potrivit. Păstrăm dialogul-sursă în aceeași împărțire cu toate formele derivate. |
| [CLINC150](https://github.com/ml-circuits-research/sop-llm-dataset/blob/main/dataset/toolVSS/CLINC.md) și [SODA](https://github.com/ml-circuits-research/sop-llm-dataset/blob/main/dataset/toolVSS/ANSWERS.md) | CLINC verifică recunoașterea intențiilor și limitele serviciilor. SODA ne dă schimbări de subiect, ton, întrebări și continuări pentru conversația obișnuită. Unele replici conțin cereri reale. Nu le etichetăm automat pe toate ca discuție socială. |
| Wikipedia, ConceptNet, fapte, relații și ontologii | Ulterior devin surse citabile pentru instrumente de informare și deducție. Verificăm dacă răspunsul este susținut de sursa observată. Glumele și ghicitorile rămân module opționale pentru exprimare. |
| Dialogurile noi din simulator | Acoperă combinațiile care lipsesc din înregistrări. În antrenare putem încerca acțiuni alternative. La test nu reutilizăm scopurile sau formulările de antrenare. Raportăm separat rezultatele pe text existent și generat. |

Refolosim firele SOP Lang deja salvate și păstrăm versiunea cititorului. Urmărim dialogul și sursa inițială ca să nu numărăm recitirile, permutările sau parafrazele drept experiențe independente. Pentru fiecare sursă adăugată la antrenare verificăm dacă ajută la rezolvarea cererilor noi sau la vorbire, în funcție de rolul ei.

## 3. Cum devine o greșeală un exemplu de învățare

1. Alegem un scop de antrenare și inițializăm lumea. Asistentul vede conversația, firele SOP Lang și rezultatele proprii. Păstrăm la fiecare pas ce crede, sursa fiecărei valori, acțiunea aleasă și efectul ei.
2. După dialog, arbitrul verifică rezolvarea. Reconstruim ce putea ști asistentul la fiecare pas din informațiile deja comunicate. O valoare încă nespusă este necunoscută. Nu o numărăm ca eroare de citire.
3. Localizăm prima abatere susținută de dovezi. Separăm o valoare omisă, interpretată greșit sau atribuită altui rol de alegerea serviciului, întrebarea inutilă, acțiunea prematură, lipsa acordului și folosirea altui rezultat. Dacă simulatorul a greșit sau cauza e ambiguă, păstrăm cazul separat.
4. Verificăm cauza reluând pasul cu o singură intervenție. De exemplu, corectăm doar legătura dintre valoarea spusă și câmpul ei și lăsăm asistentul să continue. Dacă asta rezolvă sarcina, avem un exemplu pentru interpretare. Dacă avea deja informația corectă, încercăm alte acțiuni permise din aceeași stare. Păstrăm toate căile verificate și marcăm separat continuările necunoscute.
5. Antrenăm componenta implicată pe exemplele verificate. Comparăm cu imitația la același buget. Nicio fișă privată, replică viitoare sau etichetă de test nu intră în decizia asistentului.
6. Măsurăm pe scopuri noi cum variază rezolvarea odată cu numărul de dialoguri distincte. Separat, variem trecerile prin aceleași date. Verificăm transferul pe formulările originale din SGD acolo unde avem un rezultat verificabil.

Lucrăm întâi la cereri complete, apoi la informații lipsă. Urmează folosirea rezultatelor, corecturile, conversația fără sarcină ori cererile imposibile și transferul la servicii noi cu 0, 5, 20 și 100 de exemple. Proprietarul decide trecerea la etapa următoare. După primele două, evaluăm și exprimarea prin lectură oarbă. Păstrăm circuitele syntax, procesarea în tool-uri și decodeNL.

## 4. Primul pas aprobat

**Livrabilul este un serviciu local reproductibil pe care se poate urmări o cerere de la prima replică până la ce primește omul.** Reconstruim un serviciu de consultare din rezultate istorice rezervate evaluării. În cel puțin o cerere, omul vrea să afle un detaliu disponibil doar în rezultatul apelului. Anunțăm alegerea și protocolul înainte de a măsura. Dacă există o singură operație posibilă, selecția ei nu demonstrează înțelegerea intenției.

- Construim serviciul, utilizatorul simulat, verificatorul și arbitrul. Verificăm serviciul pe apelurile înregistrate și raportăm ce nu putem reproduce. Testăm arbitrul pe rezolvări cunoscute, rezultate echivalente, valori greșite, informări omise și acțiuni fără acord.
- Pregătim cereri cu toate valorile prezente și cereri unde lipsesc informații. Pentru același scop variem ce spune omul la început. În prima situație asistentul ar trebui să poată acționa direct. În a doua trebuie să afle ce lipsește și să folosească răspunsul.
- Comparăm toolVSS actual, o politică simplă care cere câmpurile obligatorii folosind același cititor, un asistent mai puternic cu aceleași instrumente și, dacă există unul comparabil, un model pe cuvinte de dimensiune apropiată, pregătit pe aceleași date. Toți primesc aceleași condiții inițiale și propriile continuări.
- Predăm codul, datele și comenzile de reproducere, câteva conversații complete cu justificarea verdictului și un singur tabel pentru fiecare treaptă. Raportăm procente cu numitor și interval de încredere, erori executate, lungimea dialogului, cazuri nejudecabile, prima abatere, fidelitatea simulatorului și respingerile. Separăm serviciile văzute și nevăzute când există ambele.

**Acest pas s-a încheiat.** Primul pilot a folosit modelele înghețate. Proprietarul a autorizat apoi continuarea independentă, cu prioritate pentru utilitatea și naturalețea asistentului.

## 5. Ce aș corecta în propunere

- **Cauza principală rămâne deschisă.** [Cele 164 de cazuri](experiments/conditional_navigation/README.md) au fost selectate pentru o decizie între răspuns și clarificare. Programul primea două rezultate și nu alegea serviciul. Cu scopul furnizat a reușit în 164, iar cu scopul extras din text în 114. Asta justifică verificarea înțelegerii de la început. Nu demonstrează că ea explică toate eșecurile unui dialog.
- **O colecție de rezultate poate fi incompletă.** Un răspuns înregistrat poate reflecta o limită de afișare, o ordine sau o stare temporară. Nu declarăm o cerere imposibilă doar fiindcă lipsește din tabel. Separăm serviciile verificate, lumile construite pentru simulare și cazurile nejudecabile.
- **Cuvintele găsite în text nu certifică sensul.** „La șapte, nu la opt” conține ambele ore. În plus, oamenii pot oferi spontan informații. Simulatorul trebuie să aibă o regulă declarată pentru ce poate spune, inclusiv la deschidere, fără a divulga automat tot scopul.
- **Un model mare poate și el greși.** Validăm mediul prin cazuri cu soluție cunoscută. O curbă plată poate indica lipsuri în reprezentare, în acțiunile disponibile, în exemple sau în obiectivul antrenării. Aceste cauze se separă prin intervenții controlate.
- **Comparația trebuie să rămână echitabilă.** Fiecare rundă primește scopuri noi, comune tuturor variantelor din rundă. Fixăm înainte de test precizia dorită și bugetul pe baza unei probe independente. Dacă diferența dintre repere e nulă, regula de a o depăși prin precizie nu are o soluție finită. Raportăm atunci incertitudinea.
- **Fără antrenare nouă, reperul pe cuvinte poate lipsi.** Un generator de text mai vechi nu devine prin simpla redenumire o politică ce folosește aceleași instrumente. Dacă lipsește un reper echivalent, marcăm comparația ca indisponibilă și propunem separat costul ei.

## 6. Ce rămâne de decis

După primul raport, proprietarul decide dacă pornim măsurarea economiei de exemple. Reparațiile cititoarelor se verifică separat, cu versiuni și cache noi. Publicarea în demo rămâne o decizie separată.

Acesta este singurul plan curent. Observațiile reviewerului rămân în [review-feedback.md](review-feedback.md).
