# Probleme deschise în WireVM

Actualizare din 17 decembrie 2026. Prioritatea este ca răspunsul să fie corect, logic și susținut de informațiile disponibile în momentul întrebării. O formulare simplă este acceptabilă. La fiecare constatare păstrăm modelul, proba, exemplul, ipoteza și verificarea necesară pentru închidere.

[Planul curent](PLAN.md) · [Rezultate și comenzi](experiments/editor/dialogue/) · [Probleme ale cititoarelor, în soplang-nlu](https://github.com/ml-circuits-research/soplang-nlu/blob/main/known-failures.md)

## Deschis · O întrebare despre nume ajunge la proprietatea oraș

În [proba cu desenul din demo](experiments/editor/world/comparison/wireVSS-fields.json), wireVSS cere orașul în 83 din 96 de cazuri cu „What is their name?”. Instrumentul a identificat persoana, iar numele era disponibil. Cele două întrebări din probă au și introduceri diferite, deci diferența dintre ele nu izolează formularea întrebării. [La antrenare](experiments/editor/world/comparison/training-fields.json), niciun lanț de citire cu `dialog-resolve` și `dialog-report` nu folosește „their”. „His” și „her” apar cu nume și orașe. „They” apare numai cu activități. Există o corelație între pronume și proprietate pe care un model o poate folosi greșit.

[Repetarea cu un singur argument impus](experiments/editor/world/comparison/wireVSS-field-replay.json) prin `conversation_run.py world world/field_replay` păstrează toate operațiile și stările produse de model până la întrebare. În fiecare din cele 83 de cazuri, cititorul păstrase „name” ca nucleu nominal. Schimbând exclusiv `$field.city` în `$field.name`, operațiile următoare au returnat numele și dovada corectă în toate 83. Testul folosește răspunsul de referință pentru diagnostic. Rezultatul nu intră în scorul modelului. Toate cele 83 au aceeași formulare.

Propunere pentru o ediție viitoare. Reprezentați printr-un fir separat întrebarea interpretată, cu operația, referința, proprietatea, valoarea eventual testată și sursele din mesaj. Cereți ca o proprietate explicită să fie justificată prin aceste surse. Evaluați separat alegerea proprietății când atât valoarea cerută, cât și o alternativă sunt cunoscute. Verificați formulări indirecte și cazuri ambigue în care sistemul trebuie să ceară precizări.

La următoarea ediție, verificați acoperirea combinațiilor dintre tipul entității, referință și proprietate. Variați separat fiecare axă, păstrând aceeași lume pentru cereri cu proprietăți diferite și aceeași cerere pentru lumi diferite. Păstrați controale cu proprietăți necunoscute, entități multiple și cazuri în care rolul este ambiguu. Păstrați setul de evaluare separat.

## Deschis · Aceeași persoană poate avea mai multe roluri

[`dialog-relate`](browser/editor-dialogue.mjs) alocă acum un ID independent de rol. Două persoane pot avea același rol. `fresh.person` cere o identitate nouă. Cererea fără indicii suficiente poate produce o clarificare. Rămân două limite. Ediția publică nu are exemple pentru alegerea explicită a unei identități noi. Starea actuală permite un singur părinte și un singur rol pentru fiecare persoană. Același om menționat ca prieten și coleg poate fi dublat. O eventuală legătură suplimentară trebuie să aibă dovadă și să poată fi corectată.

## Deschis · Domeniul alegerilor din catalog

[Verificarea programelor traduse](experiments/schema_tools/) separă argumentele admise după tip de cele cu dovadă în mesaj. Cele 49 de valori permanente din catalog nu pot justifica o scriere de dialog. Înainte de antrenare trebuie decis cum se compilează aceeași restricție la alegere și la execuție pentru fiecare strategie. Două operații experimentale necesită patru argumente. Rețeaua actuală pe fire are trei poziții de argument. Studiul de interfață nu modifică modelul public.

## Deschis · Referințe generate de toolLLM care lipsesc din memoria de lucru

[Auditul pe 29.097 de cereri](experiments/editor/references/comparison/toolLLM-role-audit.json) localizează 1.930 din 2.138 de refuzuri la argumentul `role` al lui `dialog-relate`. Pentru „My tutor's home city is Dublin”, identificatorul necesar era `$literal.tutor`, iar modelul a propus `$literal.ton`. Mașina a respins scrierea. O întrebare ulterioară cu un pronume a găsit numai cealaltă persoană. Prioritatea propusă este alegerea din referințele cu tip admis și sursă vizibilă, cu posibilitatea de refuz. Urmărim separat scrierile corecte, identificatorii invalizi, referințele valide dar greșite și clarificările justificate.

## Deschis · Desenul influențează greșit dialogul

[Controlul pe 388 de sesiuni](experiments/editor/references/comparison/) păstrează textul, analiza, apelurile așteptate și tipurile din WordNet. Pe cererile cu o singură persoană, toolVSS trece de la 181/192 pe tabla cu opt noduri la 0/192 pe tabla inițială din demo. wireVSS trece de la 172 la 148. Într-un exemplu, „their” a ajuns o relație nouă. Pe tabla cu opt noduri modelul a cerut corect să fie identificată persoana. [După variația desenului în antrenare](experiments/editor/backgrounds/#first-comparison), toolVSS răspunde corect la 170 din 192 de cereri pe tabla din demo. În 13 din 192 de cazuri ambigue alege încă un nume fără justificare. În absența unei persoane, toate cele patru controale primesc un răspuns prudent, dar niciunul nu are traseul de dovezi corect. Într-un caz, modelul caută rolul „their”.

## Deschis · O persoană omisă poate transforma o întrebare ambiguă într-o certitudine falsă

O tipizare greșită exclude uneori una dintre cele două persoane înainte de rezolvare. Dacă „neighbor” e înregistrat ca grup, iar „tutor” ca persoană, „she” pare să aibă un singur candidat. Cu tipurile din WordNet, wireVSS dă încă 109 răspunsuri factuale pe cele 240 de cereri fără referent unic, față de 102 fără ele. Tipurile incerte trebuie păstrate ca ipoteze. Trebuie măsurate împreună clarificările corecte, afirmațiile nejustificate și întrebările inutile atunci când răspunsul este cunoscut.

## Comparația pe aceleași intrări

| Măsură | toolVSS | wireVSS |
| --- | ---: | ---: |
| [Surse păstrate](experiments/editor/dialogue/transfer/toolVSS-origins.json) din 192 de afirmații distincte în context | 59 | [33](experiments/editor/dialogue/transfer/wireVSS-origins.json) |
| Răspunsuri susținute cu același termen, din 768 | 178 | 100 |
| Răspunsuri susținute cu termen alternativ, din 768 | 0 | 0 |
| Răspunsuri factuale după ștergerea sursei, din 1.536 | 465 | [725](experiments/editor/dialogue/transfer/wireVSS-support.json) |
| Inversări complete la scrierea a două nume împreună, din 92 | 92 | [91](experiments/editor/dialogue/comparison/wireVSS.json) |

În 113 dintre cele 192 de cazuri, wireVSS a încercat să scrie o valoare fără să construiască relația necesară. Afișează numele așteptat în 512 dintre cele 1.536 de întrebări, dar numai 100 de răspunsuri au sursa corectă. Verificarea exclusiv după text ar inversa ordinea celor două modele pe această probă.

## Deschis · Referința după o schimbare a subiectului

[Controlul](experiments/editor/state/control.py) separă persoana, interlocutorul, obiectele și o cerere de clarificare. [Operațiile noi](experiments/editor/references/) folosesc clase gramaticale și tema activă. Nu cunosc genul unei persoane din nume. Colectivele și pluralul, citatele, două persoane având același rol, posesia în lanț și mai multe întrebări concurente rămân limite. O valoare găsită în baza de fapte nu trebuie să decidă la cine se referă pronumele.

În probele noi verificăm separat trei lucruri. A fost salvat corect faptul inițial? A fost selectat referentul corect sau s-a cerut o clarificare justificată? A fost reluată proprietatea cerută, cu sursa potrivită? Majoritatea formulărilor punctuale reapar și la antrenare. Nu generalizăm rezultatul la dialog liber.

## Deschis · Stocarea unei relații cu persoana corectă

**Unde se pierde informația.** Pe [proba independentă](experiments/editor/dialogue/transfer/toolVSS-origins.json), toolVSS a păstrat numele cu persoana, rolul și replica sursă corecte pentru 59 din 192 de afirmații vizate (30,7%). Cele 768 de sesiuni din fișier refolosesc 96 de istorice. Fiecare istoric are două afirmații vizate, fiecare verificată prin opt întrebări. Numărăm o singură dată fiecare sursă.

| Ce s-a întâmplat la afirmație | Surse |
| --- | ---: |
| Valoare și sursă disponibile la întrebare | 59 |
| Scriere propusă fără a lega rolul de participant | 54 |
| Nicio operație de scriere sau corecție | 36 |
| Executorul a refuzat programul | 25 |
| Alt cuvânt în locul rolului | 9 |
| Alt cuvânt în locul valorii | 9 |

La „David is my doctor.” a memorat „doctor” drept nume. La „David is your doctor.” a răspuns „Oh, really?” fără să rețină relația. Aceste erori apar înainte ca modelul să vadă întrebarea.

**De verificat.** Variază independent ordinea cuvintelor, persoana, rolul și valoarea. Verifică starea imediat după afirmație și înaintea întrebării. Compară cu aceeași întrebare pusă după stocarea corectă impusă. Păstrează separat erorile de citire, alegere a operației și legare a argumentelor.

## Deschis · Două denumiri pentru aceeași relație

„My doctor is Clara.” urmat de „Who is my physician?” cere să identificăm o relație deja introdusă. În [implementarea actuală](wirevm/tools/conversation.py), cheia conține participantul și cuvântul folosit pentru rol. `user/doctor` și `user/physician` sunt adrese diferite.

| Întrebări pe aceleași istorice, toolVSS | Sursa corectă exista | Răspuns cu sursa corectă |
| --- | ---: | ---: |
| Se repetă termenul | 236/768 | 178/768 (23,2%) |
| Termen alternativ | 236/768 | 0/768 (0%) |

[Rezultatul combinat](experiments/editor/dialogue/transfer/toolVSS-support.json) este 178/1.536 (11,6%). Eliminarea termenilor alternativi lasă **590 de ratări din 768**. Dintre acestea, 532 nu aveau sursa corectă și 58 au ratat în ciuda unei surse disponibile. Un eventual câștig prin rezolvarea sinonimelor trebuie măsurat separat.

**Ipoteză de testat.** Păstrăm formularea originală și o legăm de un rol stabil folosind dovezi lexicale și contextul. O operație ar putea propune relații candidate dintre cele existente. Modelul ar alege sau ar cere o clarificare. Un termen mai larg nu garantează identitatea. „Sibling” poate desemna mai multe persoane, chiar dacă „brother” desemnează una singură în conversație. Evităm înlocuirile globale și învățarea listei din test.

**De verificat.** Aceeași stare, întâi cu termen identic, apoi cu sinonim, termen mai larg, doi referenți posibili și sursă eliminată. Măsurăm și răspunsurile greșite apărute după extinderea potrivirii.

## Deschis · Răspunsuri afirmate fără sursă

După eliminarea propoziției relevante și reexecutarea istoricului, toolVSS a dat un răspuns factual în 465 din 1.536 de întrebări (30,3%). În 979 de cazuri a indicat explicit lipsa informației. Restul includ alte replici și refuzuri. Un apel valid poate citi un fapt real despre altcineva.

**De verificat.** Repetă întrebarea cu și fără sursă, păstrând persoana distractoare. Verifică subiectul, proprietatea, valoarea și proveniența. Raportează simultan răspunsurile susținute și afirmațiile fără suport ca să nu premiem refuzul permanent.

## Deschis · Inversarea vorbitorului și a interlocutorului

În [cele 92 de sesiuni ale editorului](experiments/editor/dialogue/comparison/toolVSS.json) cu aceeași formulare „Call me Grace. I will call you Marco.” și nume variate, toolVSS a inversat ambele atribuiri în toate cazurile. În 48 a inversat și interogarea. Textul afișat părea corect, deși a consultat persoana greșită. Aceste cazuri repetă o construcție, deci nu estimează rata generală.

**De verificat.** Schimbă independent ordinea enunțurilor și a întrebărilor. Include una sau mai multe afirmații într-un singur mesaj. Verifică fiecare scriere înainte de a evalua răspunsul.

## Deschis · Reacțiile sociale nu urmăresc automat situația

Pe 1.572 de mesaje izolate SODA, [toolVSS](experiments/editor/dialogue/comparison/toolVSS-social.json) a ales familia de răspuns etichetată în 58,2% din cazuri după adăugarea dialogurilor mixte, față de 58,5% anterior. [wireVSS](experiments/editor/dialogue/comparison/wireVSS-social.json) a trecut de la 58,7% la 57,3%. Ambele intervale de 95% pentru diferență includ zero. Etichetele sunt aproximative. Potrivirea cu o etichetă nu stabilește dacă răspunsul chiar este potrivit.

La un enunț despre ajutorul primit de la cineva, un apel `tool.dialog-reply` poate exprima bucurie fără să lege persoana de activitatea despre care se discuta. O întrebare ulterioară nu poate recupera acea legătură. Un mesaj cu două afirmații și o întrebare poate salva afirmațiile și omite întrebarea.

**De verificat.** Pe conversații cu o activitate, o persoană care ajută și o întrerupere, verifică dacă următoarea întrebare despre activitate primește persoana corectă. Schimbă un participant sau elimină sursa. Separă reușita de a stoca situația, de a răspunde și de a realiza ambele cerințe în același mesaj.

## Reproducere și actualizare

Comenzile pornesc din rădăcină, după [pregătirea datelor și a modelului](experiments/editor/dialogue/README.md#run). Așteaptă terminarea fiecărei comenzi. Ultima citește traseele locale salvate de penultima.

```sh
dialogue dialogue/measure toolVSS
dialogue dialogue/support toolVSS
dialogue dialogue/source_audit toolVSS
```

Când se rezolvă o problemă, adăugăm aici revizia, testul de regresie și rezultatul înainte și după pe aceleași intrări. Păstrăm exemplele inițiale.
