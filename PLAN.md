# Asistentul cu editor · 17 decembrie 2026

**În așteptarea review-ului.** Am unificat reprezentarea stării, verificarea contractelor și calculul intrărilor. Am verificat programe de referință cu toolurile reale. Antrenarea celor trei strategii rămâne oprită la cererea proprietarului. [Demo-ul public](https://ml-circuits-research.github.io/nlu-demo/) folosește versiunea anterioară.

[Verificări, comenzi și rezultate](experiments/editor/circuits/) · [Structura stării](experiments/editor/world/) · [Probleme deschise](open-issues.md)

## Ce vrem să aflăm după review

Poate asistentul să urmărească faptele, corecturile și pronumele pe parcursul unei discuții în care omul editează și o diagramă? Un exemplu bun este aceeași întrebare despre o persoană, cu numele schimbat în starea lumii și cu un desen fără legătură. Răspunsul trebuie să urmărească persoana. O comandă de desenare trebuie să păstreze faptele. Dacă două referințe sunt la fel de plauzibile, asistentul trebuie să ceară clarificare.

## Ce fire ajung la modele

O afirmație este un singur fir `state.claim`. Subiectul și vorbitorul sunt referințe către `state.entity`. Proprietatea, valoarea, polaritatea și numărul replicii vin din aceeași afirmație. După o corectură, afirmația veche rămâne în fișierul sesiunii, iar modelul vede afirmația activă. La o întrebare cu pronume, `tool.dialog-resolve` poate întoarce un `dialog.subject` împreună cu motivul alegerii în `dialog.binding`. `tool.dialog-field` leagă proprietatea de subiect și produce `dialog.address`. `tool.dialog-read` citește adresa și întoarce `dialog.finding`, pe care îl poate folosi `tool.dialog-report`.

[Modulele](worlds/editor/modules.sop) declară proprietarul fiecărui tip și ce alte tipuri poate referi. Dialogul și desenul folosesc valori și dovezi comune, fără referințe directe între cele două domenii. Numai aplicația le reunește în sesiune. Verificarea de încărcare a trecut pentru toate cele 65 de scheme importate. Editorul folosește [schemele proprii](schemas/worlds/editor/) și preia cunoaștere selectiv, de exemplu numele culorilor. [Registrul](worlds/editor/families.json) explică diferențele față de schemele existente.

## Cele nouă puncte de review

| Punct | Ce s-a găsit și ce am schimbat | Ce rămâne de verificat |
| --- | --- | --- |
| 1. Liste ascunse în cod | Verificarea anterioară acoperea numai Python. [Controlul actual](tools/check-collections.py) verifică și JavaScript, interfața și generatoarele editorului. [Inventarul](tests/tool-collections.csv) arată expresia și motivul. Am scos excepțiile pe bază de amprente. | O listă nouă sau o intrare învechită pică testul. O ramură individuală ori o listă calculată dinamic poate scăpa. |
| 2. WebMeet | Tiparele selectau și etichetau doar 68 din 1.500 de comenzi din proba veche. Am scos proba din evaluare și am exclus din selecția modelelor 140 de cereri de dezvoltare și din test 125. | Cele 10.853 de prezentări de antrenare cu această proveniență rămân etichete aproximative. E nevoie de o probă de transfer cu efecte observate independent. |
| 3. Ce văd modelele | [Un singur encoder JavaScript](browser/editor-wires.mjs) produce trăsăturile pentru ambele VSS, inclusiv în Python. [Rolurile și opțiunile](worlds/editor/observations.json) sunt declarate. O cheie absentă sau de tip greșit oprește validarea. | Alegerea trăsăturilor e proiectată de noi. După acord putem măsura separat efectul eliminării căilor prin sintaxă și al claselor de valori. |
| 4. Generatoarele | [Vocabularul de simulare](experiments/editor/client-pools.csv) are ponderi explicite. Am separat animalele de relațiile dintre persoane. [Bugetele pe familii](experiments/editor/client-mix.csv) au scopuri declarate. [Cele patru serii](experiments/editor/circuits/generation.txt) au aceleași amprente ca înainte. | Ponderile istorice sunt alegeri practice. Nu avem o demonstrație că ele explică diferența dintre formulările cunoscute și cele noi. |
| 5. Vocabular comun | [Paleta](worlds/editor/palette.csv) folosește 17 culori și o variantă de scriere din [k.colours](worlds/k.colours/shards/colours-css.sop). Păstrăm nuanțele editorului. Formele se iau din catalog, iar pronumele din [aceeași sursă](worlds/editor/references.sop). | O denumire geometrică din k.shapes nu garantează că există o funcție de desenare SVG. |
| 6. Decizii simbolice | [1.200 de sesiuni](experiments/editor/circuits/provider-check.json) verifică toolurile cu apeluri furnizate. Din [9 cereri interceptate de ajutor](experiments/editor/circuits/shortcuts-before.json) pe 28.972 au rămas [zero](experiments/editor/circuits/shortcuts.json). Comenzile explicite de ajutor și layout rămân disponibile. | Alegerea apelurilor de către model și calitatea limbii rămân de măsurat separat. |
| 7. Corecția scorului | Antrenarea corecției era în `order_only.py`. Am eliminat-o împreună cu ajustarea de scor și acceptarea arhivei suplimentare. Ordinea cheilor repetate rămâne o observație din fir. | Refacem măsurarea după antrenarea normală. |
| 8. Copiere în toolLLM | [Lista de copiere](browser/editor.mjs) folosește identificatorii `vm.value` ai citirii curente în simulator și în browser. Am verificat diacritice, repetiții și valori cu semn. | Cititorul poate omite informație. Modelul poate folosi un identificator inexistent, iar executorul îl refuză. |
| 9. Limite și parametri | [O singură configurație](worlds/editor/limits.json) stabilește limitele. Cea mai mare intrare VSS verificată a avut 161 de poziții, din 256 disponibile. | Proprietarul a amânat studiul ferestrei. Pentru stări active foarte mari încă nu avem selecție automată a subgrafului relevant. |

## Ce înseamnă rezultatele

[Reexecutarea](experiments/editor/circuits/migration-effects.json) compară starea, răspunsul și efectele înainte și după migrare pe **986.081 de pași**. Include pașii folosiți numai pentru a reconstrui contextul. [Controlul de contract](experiments/editor/circuits/runtime-contracts.json) acoperă toate cele 60 de apeluri selectabile, 15 de dialog și 45 de desenare. Cele [516 cereri](experiments/editor/circuits/runtime-parity.json) compară executorul din browser, rulat în Node, cu accesul prin Python.

[Pe cele 1.200 de sesiuni de referință](experiments/editor/circuits/provider-check.json), scenariul stabilește dinainte persoana, proprietatea și valoarea. Am verificat 1.320 de răspunsuri cu valoare, 120 de clarificări și 120 de cazuri fără informație. Testul acoperă 10 familii simulate și folosește apelurile cunoscute. O greșeală ca alegerea orașului când întrebarea cere numele poate reapărea la model.

[Dimensiunea sesiunilor](experiments/editor/circuits/sessions.json) limitează concluziile. Am verificat salvarea și reîncărcarea după 13.679 de cereri în 1.709 sesiuni de cel puțin cinci cereri. Cele exclusiv de dialog au cel mult 7 cereri. Cele mixte ajung la 13. Există 559 de sesiuni cu cel puțin 10 cereri și toate includ și desenare.

## Următoarea comparație, după acord

1. Pe [aceleași surse](experiments/editor/circuits/dataset.json) refacem observațiile în memorie cu implementarea aplicației. 895.889 de prezentări includ 730.491 de cereri din sursele inițiale și 165.398 de repetări de dialog cu alt desen inițial. Cele 40.425 de cereri folosite doar pentru context nu primesc țintă de învățare.
2. Antrenăm toolVSS și wireVSS de la zero și reluăm ajustarea toolLLM de la FunctionGemma 270M. Selectăm pe cele 20.530 de cereri de dezvoltare. Nicio strategie nu primește transcrierea discuției.
3. Testăm pe 28.972 de cereri din 14.322 de sesiuni. Fiecare strategie continuă din starea creată de propriile apeluri. Raportăm familia primei operații, operația, argumentele, efectele, sprijinul factual, refuzurile, modificările nesolicitate și sesiunile complet rezolvate. [Auditul de suprapunere](experiments/editor/circuits/overlap.json) a găsit 5.552 de texte identice cu un text de antrenare. După normalizarea literelor și punctuației sunt 5.558, separat de cele 23.414 formulări nevăzute, numărate ca cereri.
4. Verificăm apoi exporturile compacte și paritatea de inferență cu browserul înainte de orice schimbare în demo. Rezultatele de mai jos descriu alte versiuni.

## Istoric · 17 decembrie · antrenarea anterioară pe starea SOP

[Execuția verificată a exemplelor](experiments/editor/world/comparison/runtime-inputs.json) a trecut pe 895.889 prezentări de antrenare și 20.670 de dezvoltare, cu 2.698.000 de decizii VSS inclusiv opririle. Prima pornire VSS a găsit zero loturi după trecerea de la fișiere la RAM. Am corectat masca booleană, am verificat selecția efectivă a ambelor seturi și am reluat de la zero.

[toolVSS](experiments/editor/world/comparison/toolVSS-fit.json) și [wireVSS](experiments/editor/world/comparison/wireVSS-fit.json) au terminat câte șase treceri. Eroarea de dezvoltare a selectat trecerile 2 și 3. [Cele 516 cereri](experiments/editor/world/checks.json) care acoperă toate toolurile și [1.352 de cereri despre persoane](experiments/editor/world/people-checks.json) au coincis la rularea cu aceleași greutăți de 8 biți în PyTorch și JavaScript. Asta include refuzurile comune.

[toolVSS în rulare liberă](experiments/editor/world/comparison/toolVSS-total.json) rezolvă 21.623/29.097 de cereri. Pe desenul din demo, a dat răspunsul cu sursa corectă în [144/192 de situații cu o persoană](experiments/editor/world/comparison/toolVSS-boards.json), față de [0/192 anterior](experiments/editor/references/comparison/toolVSS-boards.json). A făcut 14 modificări nedorite în 14.013 cereri de dialog. [wireVSS în rulare liberă](experiments/editor/world/comparison/wireVSS-total.json) rezolvă 22.148/29.097 de cereri. Față de ediția anterioară, rezultatul general scade de la 77,3% la 76,1%. Desenul se schimbă corect la 12.692/12.877 de cereri de editare, iar schimbările nesolicitate în dialog scad de la 41 la 8. Pe cele 128 de dialoguri separate de desen a rezolvat toate etapele în 92 de cazuri, față de 88 anterior.

[Clasificarea după primul apel](experiments/editor/world/comparison/wireVSS-execution.json) este aproape perfectă la wireVSS. A ales un tool de desen la toate cele 15.084 de cereri de desen și la 15 din 14.013 cereri de dialog. În comparația cu [toolVSS](experiments/editor/world/comparison/toolVSS-execution.json), diferența de 525 de cereri rezolvate vine în cea mai mare parte din desen, unde avantajul este de 513 cereri. La dialog cele două modele rezolvă 8.689, respectiv 8.677 de cereri. Versiunea aceasta a fost oprită înainte de comparația cu toolLLM. Site-ul încă folosește greutățile anterioare.

[Proba separată de referințe](experiments/editor/world/comparison/wireVSS-boards.json) arată o regresie la wireVSS. Cu desenul inițial din demo, reușește 85/192 de răspunsuri despre o singură persoană, față de [148/192 anterior](experiments/editor/references/comparison/wireVSS-boards.json). Cu două persoane, cere lămuriri justificate în 115/192 de situații. În aceleași condiții toolVSS reușește 144/192 și 164/192. Cazurile sunt simulate, cu roluri noi și puține formulări distincte.

### Unde se pierde rezultatul

Un exemplu de desen cere un anumit efect vizibil. Testul strict cere în plus starea dialogului, selecția, clarificările și răspunsul potrivit. În 979 de editări wireVSS și 1.320 de editări toolVSS, desenul final e cel cerut, dar testul strict a eșuat. Un nume memorat greșit poate afecta acest scor până la sfârșitul sesiunii. Diferența de 513 cereri în favoarea wireVSS la testul strict pe cereri de desen se reduce la 259 de editări vizibile corecte în plus pe cele 12.877 ce cer o schimbare.

| Ce se întâmplă în editările ratate | [toolVSS](experiments/editor/world/comparison/toolVSS-edits.json) | [wireVSS](experiments/editor/world/comparison/wireVSS-edits.json) |
| --- | ---: | ---: |
| Primul apel diferă | 168 | 60 |
| Primul apel coincide, apoi diferă succesiunea operațiilor | 19 | 35 |
| Aceleași operații, alte argumente | 251 | 69 |
| Program identic, stare anterioară diferită | 6 | 21 |
| Total | 444 | 185 |

Am executat din nou programele identice, pe starea așteptată la intrarea în pasul respectiv. Toate cele 27 au reușit. Un exemplu de eroare de argument este schimbarea destinației unei săgeți. toolVSS greșește destinația în 80 de editări. La wireVSS, în 25 de cazuri lipsește redimensionarea după mutarea unui nod. Comanda cu patru numere poate pierde și coordonata corectă.

Pe [aceleași desene](experiments/editor/world/wording.py) am comparat cele două formulări pregătite înainte de antrenare. O variantă de coordonate lipsise din perechile originale. Cererea ei rămâne în testul principal. [wireVSS](experiments/editor/world/comparison/wireVSS-wording.json) ratează 97/4.845 editări pe formulările de test și 4/4.845 pe cele în stilul antrenării. [toolVSS](experiments/editor/world/comparison/toolVSS-wording.json) ratează 298, respectiv 91. La fonturi trec de la 100/127 și 10/127 la 127/127 ambele. La conexiuni, toolVSS ratează 80/1.454 și 82/1.454. Reformularea ajută la fonturi, dar nu rezolvă alegerea capătului săgeții. Testul include efectele formulării asupra citirii sintactice și a apelurilor precedente din aceeași sesiune.

La 4.134 de întrebări despre o valoare cunoscută, cu adresă verificabilă, [wireVSS](experiments/editor/world/comparison/wireVSS-fields.json) a ratat 1.111. În 560 nu a avut valoarea cu proveniența corectă în momentul întrebării. În 551 a avut-o și a greșit totuși. [toolVSS](experiments/editor/world/comparison/toolVSS-fields.json) a ratat 1.260, dintre care 738 fără dovada completă și 522 cu ea. Sunt necesare atât verificări la scriere, cât și teste separate pentru alegerea persoanei și a proprietății. [Problemele și exemplele](open-issues.md) includ identitatea persoanei, care este acum legată de rol.

## Cum facem exemplele și cum verificăm învățarea

O lecție pornește de la lumea inițială, mesajul omului, analiza lui sintactică, un program SOP și un rezultat așteptat. De exemplu, dacă omul cere săgeata Client → API, contează ambele capete și direcția. O săgeată inversă e o greșeală, chiar dacă se desenează fără erori.

| Sursă | Cereri folosite într-o trecere |
| --- | ---: |
| [Set inițial, desen și dialog](experiments/editor/revision/) | 345.324 |
| [Reformulări adăugate](experiments/editor/paraphrases/) | 102.517 |
| [Situații de dialog](experiments/editor/dialogue/) | 195.067 |
| [Pronume și referințe](experiments/editor/references/) | 87.583 |
| [Repetări cu alt desen](experiments/editor/world/dataset.json) | 165.398 |
| Total | 895.889 |

O situație simulată stabilește cine a spus ce. Reformulările trec printr-o verificare separată de sens. Chiar și așa, execuția singură nu poate detecta un program care împărtășește aceeași eroare de interpretare cu rezultatul așteptat. La pronume, 181 dintre cele 197 de formulări normalizate de test apar și la antrenare. Testăm mai ales schimbarea răspunsului odată cu situația.

Înainte de antrenare pornim de la starea inițială și rulăm programele cu executorul JavaScript din browser. La fiecare mesaj nou păstrăm lumea care a rezultat. Cele 40.425 de rânduri suplimentare pentru refacerea contextului nu primesc pondere la antrenare. La schimbarea unui tool refacem în RAM toate observațiile. Dacă se schimbă efectul așteptat, oprim pregătirea și analizăm diferența. Schimbarea cititorului cere recitirea textelor afectate. Schimbarea argumentelor unui tool cere și actualizarea programelor care îl apelează.

| Model | Cum folosește lecția |
| --- | --- |
| toolVSS | Combină firele cererii și ale stării. Învață să aleagă următorul apel și argumentele. Poate vedea ce a întors apelul anterior. |
| wireVSS | Citește aceleași fire ca secvență cu atenție și învață aceleași decizii pas cu pas. |
| toolLLM | Primește textul curent, formele de copiere a cuvintelor și descrierea stării. Scrie programul întreg, inclusiv referințele către rezultate pe care încă nu le-a văzut. |

Modelul nu vede conversația anterioară. La antrenare învață din pașii demonstrației verificate. La test fiecare politică alege singură pașii și își continuă propria stare. Măsurăm separat alegerea operației, efectul asupra lumii și sursa răspunsului. [Comenzi de reproducere](experiments/editor/world/#paired-training-on-the-live-world).

## 17 decembrie · verificarea fiecărui rezultat

[Contractele de ieșire](worlds/editor/effects.sop) și [verificatorul comun](browser/tool-contract.mjs) se aplică după fiecare apel, inclusiv la rularea din Node. Verificăm tipurile și ordinea rezultatelor obligatorii, câmpurile, referințele, autorul rezultatului și domeniile în care toolul poate scrie. O eroare anulează tranzacția. Un fir corect structural poate totuși atribui o afirmație persoanei greșite.

Am verificat toate cele 29.097 de cereri de test cu programele de referință prin `conversation_run.py world runtime_check test`. [Raportul](experiments/editor/world/comparison/runtime-test.json) consemnează rezultate identice pentru stare și răspuns. Diferențele față de arhivă sunt amprentele SVG. [Testele negative](tests/js/tool-contract.test.mjs) includ ruperea celei de-a doua operații după o selecție reușită. Urmează evaluarea politicilor reantrenate în rulare liberă.

## 17 decembrie · o singură implementare a stării și a toolurilor

[Contract și comenzi](experiments/editor/world/) · [Build din două repo-uri](demo/) · [Migrarea lumilor](docs/migration/)

Am integrat `claude/import-knowledge-worlds` în `main`. Importul intact se poate verifica în `7c85f029` față de cele trei manifeste, cu 5.759 de fișiere. Motorul, schemele, importatoarele și validatorul sunt în WireVM. [soplang-nlu](https://github.com/ml-circuits-research/soplang-nlu/commit/810969e) poate citi cunoașterea din WireVM. Cele două repo-uri vechi rămân surse istorice. Nu am modificat lucrul local din ele.

| Ce am verificat | Rezultat |
| --- | --- |
| [Tooluri și circuite](experiments/editor/world/contracts.json) | 15 de dialog și 45 de desen. Toate cele 516 circuite de execuție și 1.032 de stări SOP au trecut verificarea. |
| [Date de antrenare](experiments/editor/world/inputs.json) | 730.491 de cereri de antrenare și 20.670 de dezvoltare. Verificarea intrărilor a durat 276,5 s cu opt procese. În șase cazuri diferă doar dimensiunea automată a etichetei. Niciun exemplu exclus. |
| [Test](experiments/editor/world/test.json) și [dezvoltare](experiments/editor/world/dev.json) | Starea publică și răspunsul au coincis la 29.097/29.097 și 20.670/20.670 de cereri când am executat programele de referință. Amprentele SVG diferă la 12.923, respectiv 10.588. |
| [Execuție prin Node și browser](experiments/editor/references/checks.json) | 516/516 rezultate identice la reluare și pentru fiecare model VSS. Au fost trei refuzuri comune pentru toolVSS și unul pentru wireVSS. |
| [Test Chromium](demo/smoke.mjs) | Cele trei modele cu rVSS și toolVSS cu brainVSS au adăugat Spark și au restaurat starea. Fișierul invalid a fost refuzat fără pierderea stării. La „Hello!”, toolVSS a răspuns greșit „Take care!”. |
| Teste automate | 67 Python, 4 Node, 18 teste de integrare NLU. În motor, sursa și pachetul au trecut fiecare 1.093 de teste, cu 12 omise și un TODO. |

Aceste rezultate verifică mecanismul. Greutățile rămân cele antrenate anterior. Am văzut rezultatele de test înainte de corecția lexicală. WordNet clasifica un depozit drept obiect chiar când avea rol de loc. [Cele 52 de stări diferite](experiments/editor/world/role-before.json) au motivat păstrarea tipului declarat atunci când ambele tipuri acceptă aceleași pronume. Repetarea probei verifică regresia. Pentru generalizare avem nevoie de dialoguri noi.

**Pentru review.** Am construit din două clone fără dataseturi. `env.sh` stabilește calea absolută a motorului. Variabilele cer `parse(..., variables=True)` la citirea regulilor și sunt respinse în fapte. Vederea generată folosește copii izolate. Toate cele 65 de scheme se încarcă, iar validatorul a acceptat 1.552 de fișiere. `validate.mjs` folosește și schema sesiunii. Biblioteca importată păstrează licențele pe module. Demo-ul include vocabularul compact cu licența WordNet și modelele cu termenii lor. A rămas eroarea istorică de vocabular din `tools/knowledge-worlds/tests/ask-real.test.mjs`, „a word for every key”, la `k.biographies`.

**Înainte de reantrenare.** Păstrăm cererea, citirea ei, starea inițială, programul și efectul așteptat. Toolurile JS generează observațiile în RAM. La evaluare fiecare model își continuă propria stare. Verificăm separat aceeași conversație pe desene diferite, aceeași întrebare după schimbarea persoanei și aceeași diagramă cu cereri diferite. Măsurăm efectul, atribuirea corectă, clarificările și modificările nesolicitate. În [comparația existentă](experiments/editor/references/comparison/routing.json), la 10.577 de cereri de desen, primul apel a fost de desen în 10.576 de cazuri pentru fiecare VSS și 10.577 pentru toolLLM. Asta măsoară alegerea familiei, fără să garanteze operația sau argumentele.

## 17 decembrie · rezultatele de peste noapte

Am încheiat antrenările și evaluările. [Comparația comună](experiments/editor/references/comparison/paired.json) folosește 730.491 de cereri de antrenare și 29.097 de cereri de test în 14.447 de sesiuni, cu starea construită de fiecare asistent. Aceste cifre sunt pentru modelele locale necomprimate, fără WordNet. Cele două modele VSS au făcut câte șase treceri, iar [FunctionGemma 270M](experiments/editor/references/comparison/gemma-fit.json) două treceri în 5 ore și 45 de minute.

| Măsură | [toolVSS](experiments/editor/references/comparison/toolVSS-total.json) | [wireVSS](experiments/editor/references/comparison/wireVSS-total.json) | [toolLLM](experiments/editor/references/comparison/toolLLM-total.json) |
| --- | ---: | ---: | ---: |
| Cereri rezolvate din 29.097 | 73,2% | 77,3% | 79,5% |
| Modificări corecte ale tablei din 12.877 | 12.688 | 12.609 | 12.870 |
| Modificări nesolicitate în 14.013 cereri de dialog | 1 | 41 | 0 |
| Răspunsuri cu sursa corectă din 5.013 | 3.644 | 3.734 | 3.627 |
| Dialoguri de editare rezolvate integral din 128 | 82 | 88 | 89 |
| Clarificări corecte pe 120 de cereri cu două persoane | 79 | 11 | 0 |

Pe testul de desen, toolLLM a reușit și [1.454 din 1.454 de comenzi cu ținta mutată pe a treia săgeată](experiments/editor/references/comparison/edge-bindings.json). Pe proba independentă de memorie, [toolLLM](experiments/editor/references/transfer/toolLLM-support.json) a răspuns cu sursa corectă la 560 din 768 de cereri care păstrau rolul și la zero din 768 care foloseau un sinonim. La eliminarea sursei a făcut zero afirmații factuale din 1.536. Pe sinonime și cele două modele VSS au obținut zero.

[Auditul apelurilor](experiments/editor/references/comparison/toolLLM-role-audit.json) arată că 1.930 dintre cele 2.138 de refuzuri ale mașinii pentru toolLLM vin de la o referință invalidă pentru rol. Toate cele 120 de situații ambigue din această probă folosesc aceleași două roluri. Vecinul a fost înregistrat de fiecare dată. Pentru tutore, modelul a generat `ter` în 72 de cazuri și `ton` în 48. În fiecare caz a rămas o singură persoană, iar modelul a dat o valoare în loc să ceară lămuriri. Rata nu se generalizează la toate pronumele. Pe [proba cu 48 de roluri](experiments/editor/references/comparison/toolLLM-boards.json) și tabla demo, cu WordNet, a cerut corect clarificarea în 53 din 192 de situații. Pentru reproducerea auditului folosiți `reference_job references/role_audit` după [evaluarea principală](experiments/editor/references/#reproduction).

[Diagnosticul cu starea anterioară verificată](experiments/editor/references/comparison/toolLLM-diagnosis.json) ridică toolLLM de la 653 la 1.412 din 1.440 de decizii legate de referințe. O prioritate justificată este să limităm argumentele de tip referință la identificatorii existenți și compatibili cu schema. Rămâne de verificat dacă scad și alegerile greșite între două referințe valide.

Separat, [wireVSS cu desene inițiale diferite](experiments/editor/backgrounds/comparison/wireVSS-total.json) a rezolvat 73,8% din 29.097, față de 77,3% inițial. Cu WordNet, în [1.200 de dialoguri despre referințe](experiments/editor/backgrounds/comparison/wireVSS-lexicon.json), a urcat de la 726 la 874 de sesiuni corecte integral. Dar după eliminarea sursei din testul independent, afirmațiile factuale au crescut de la [69](experiments/editor/references/transfer/wireVSS-lexicon-support.json) la [446](experiments/editor/backgrounds/transfer/wireVSS-lexicon-support.json) din 1.536. Doar cele două modele VSS au primit varianta de antrenare cu table modificate. Păstrăm demo-ul public neschimbat.

## Regula de lucru pentru toate cele trei modele

Modelul vede cererea de acum și starea structurată produsă de tooluri. Transcrierea rămâne pentru interfață și audit. Nici replicile anterioare, nici sintaxa lor nu intră la model. Toolurile rezolvă referințele și păstrează faptele cu sursă, tema, întrebările fără răspuns și operațiile incomplete. Modelul alege apelurile și referințele din cererea curentă. Dacă două persoane sunt posibile, existența unui răspuns pentru una nu este dovadă că despre ea s-a întrebat.

1. [Intrare fără istoric](experiments/editor/state/) cu rezultate de control pentru toolVSS și wireVSS. Am întrerupt antrenarea veche a lui toolLLM, care încă citea transcrierea.
2. [Legarea pronumelor](experiments/editor/references/) și continuarea întrebărilor după clarificări. Am adăugat 20.000 de sesiuni de antrenare și 1.200 de test. Toate cele trei strategii folosesc aceleași 730.491 de cereri de antrenare. Evaluăm separat starea obținută, originea răspunsurilor, clarificările și modificările de desen.
3. Modelele din demo și rezultatele lor istorice se disting de măsurătorile pe datele noi. Verificăm fiecare arhivă și execuția în JavaScript înainte de înlocuire.

## Legarea pronumelor și rolul tablei

[Rezultatele, comenzile și exemplele din browser](experiments/editor/references/comparison/) separă calitatea faptelor deja salvate de alegerea următorului apel. Cu starea anterioară verificată, ambele modele VSS salvează corect 240 din 240 de actualizări formulate cu pronume. Cu propriile înregistrări reușesc 56 și 204. Verificarea cu stare corectă este doar un diagnostic.

Am testat o sursă externă pentru tipul rolului. Toolul de relații consultă WordNet înainte de prima scriere când toate sensurile substantivului indică aceeași categorie. Pe cele 48 de roluri ale [testului separat](experiments/editor/references/people.json), îmbunătățirea depinde de tabla pe care a fost rulat testul. Aceeași întrebare despre aceeași persoană ajunge să fie rezolvată diferit după schimbarea unui desen fără legătură. Păstrăm modelele ca referință locală. [Antrenarea cu table variate](experiments/editor/backgrounds/) schimbă numai desenul inițial în 107.498 de sesiuni de antrenare. Păstrăm exact aceleași cereri, apeluri și răspunsuri. Verificăm dacă diferența dispare pe proba înghețată și dacă se păstrează capacitatea de a edita.

Prima măsurare după reantrenare, cu aceeași ontologie și aceleași două formulări ale întrebării, este [aici](experiments/editor/backgrounds/#first-comparison). Pentru toolVSS, pe configurația de start a demo-ului, răspunsurile susținute despre o singură persoană cresc de la 0 la 170 din 192. Clarificările corecte când sunt două persoane cresc de la 0 la 178 din 192. Pe tabla inițială cu opt noduri scad de la 181 la 173 și de la 179 la 177. Este o probă locală pe modele necomprimate.

**Decizie pentru toolVSS.** [Comparația integrală](experiments/editor/backgrounds/#main-test-before-adding-wordnet) exclude această versiune de la publicare. Fără WordNet, reușita pe cele 29.097 de cereri a scăzut de la 73,2% la 68,0%. Cu aceeași versiune WordNet, reușita integrală pe cele 1.200 de sesiuni de referințe a scăzut de la 768 la 586. În 84 din 240 de situații fără o persoană identificată univoc a dat un răspuns factual, față de 16 anterior. Schimbarea tablei la inferență a scos în evidență o dependență de context irelevant. Reantrenarea de la zero a redus sensibilitatea la această schimbare pe proba îngustă, dar a introdus alte pierderi. Nu avem un test de uitare după antrenare succesivă.

## Prioritatea curentă · dialog și desen în aceeași sesiune

[Ontologia, operațiile și planul de antrenare mixtă](experiments/editor/dialogue/plan.md) pornesc de la [inventarul surselor](experiments/editor/dialogue/inventory.json). Relațiile și evenimentele se păstrează în starea conversației, separat de selecția și istoricul desenului.

[Cele două modele VSS reantrenate](experiments/editor/varied/) rezolvă fiecare 101 din 128 de sarcini scurte. Ambele ratează cel puțin o cerere în fiecare dintre cele 240 de dialoguri mixte de 12 pași. Cu apelurile impuse, toate trec. Cele trei apeluri de dialog ale editorului actual aleg o replică, salvează un nume sau îl citesc.

Toolurile trebuie să lege o entitate de alta, să păstreze sursa afirmației, să corecteze un fapt, să caute în ambele sensuri și să întrebe când lipsesc date. Selecția desenului și subiectul discuției au identități separate. Verificăm și dacă editarea se păstrează atunci când intervenim în conversație. Datele și comparația rămân comune celor trei strategii.

[Prima implementare](experiments/editor/dialogue/) are 13 operații noi, 8 categorii de entități și 15 proprietăți. [Testul cu apeluri impuse](experiments/editor/dialogue/transfer/scripted-dialogue.json) verifică execuția. În comparația între modele, prioritatea este corectitudinea susținută de date. Un răspuns despre altă persoană care conține accidental valoarea căutată e o eroare de atribuire. Numărăm separat răspunsurile fără suport, scrierile accidentale, folosirea unui fapt corectat, clarificările și efectele asupra desenului.

[Datele comune](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-dialogue-v1) păstrează 447.841 de cereri anterioare și adaugă 195.067 în 22.016 sesiuni sintetice. Am verificat prin reexecuție și schemă toate cele 249.781 de rânduri noi sau migrate, inclusiv dezvoltarea și testul. Din cele trei cereri fără citire rVSS, brainVSS le-a citit pe toate. Textele și ambele versiuni de cititor sunt în registrul de erori. Testul separat are 1.200 de conversații noi și 10.609 cereri. Reușita execuției cu apeluri impuse nu arată încă dacă modelul alege corect.

[Primele două modele mixte](experiments/editor/dialogue/comparison/) trec integral 814 (toolVSS) și 770 (wireVSS) dintre cele 1.200 de dialoguri ale simulatorului. Pe cele 192 de afirmații vizate în istoricele probei independente, doar 59 și 33 sunt disponibile ulterior cu persoana, rolul, valoarea și sursa corecte. [Pachetele comprimate](models/editor/dialogue/) sunt pentru verificare locală. Demo-ul rămâne la versiunea de mai sus.

## Comparația anterioară din 16 decembrie

[Rezultatele și metoda](experiments/editor/revision/comparison/) sunt pentru modelele locale antrenate pe aceleași 345.324 de cereri. Păstrăm momentan versiunea publică. Niciun candidat nu domină toate probele.

| Rezultat | wireVSS | toolVSS | toolLLM |
| --- | ---: | ---: | ---: |
| Primul tool corect, 13.213 cereri | 98,3% | 98,8% | 97,9% |
| Cererea rezolvată, 13.213 cereri | 86,2% | 86,3% | 88,9% |
| Dialoguri separate rezolvate până la capăt, din 128 | 98 | 70 | 62 |
| Ținta mutată pe a treia săgeată, din 1.454 | 1.424 | 1.362 | 0 |

toolLLM a indicat prima săgeată la toate cele 1.454 de comenzi inițiale. Generatorul folosea numai primele două săgeți ca ținte. [Modulul de înlocuire](https://github.com/ml-circuits-research/sop-llm-dataset/tree/main/dataset/assistant/editor-connection-order-v1) variază separat poziția vizuală și ordinea din date. Păstrează aceleași 25.831 de cereri de antrenare. Niciunul dintre cele trei modele comparate nu a văzut modulul corectat.

## Comenzile dictate și diversitatea limbajului

[Comparația comună](experiments/editor/revision/comparison) urmărește primul tool, toată secvența, argumentele și efectul real. Pe 4.423 de sesiuni, schimbarea formulării de la cea de test la cea familiară ridică succesul pe cele 5.075 de cereri de la 80,4% la 99,9% pentru wireVSS și de la 80,2% la 98,3% pentru toolVSS și de la 80,4% la 85,7% pentru toolLLM. Este un diagnostic pe modelele locale, înainte de extinderea limbajului de antrenare.

[Datele suplimentare](experiments/editor/paraphrases) se construiesc separat prin Pworker. Numărăm formulările distincte după eliminarea valorilor, verificăm sensul cu alt model și reexecutăm instrucțiunile pe desenul de origine. Seturile de test și dezvoltare rămân fixe. [Cele 102.517 de alternative distincte](https://github.com/ml-circuits-research/sop-llm-dataset/tree/1f68eb0e/dataset/assistant/editor-wording-v1) acoperă 11.609 cereri de antrenare. Numai 5.017 au ajuns la cel puțin zece variante. Exemplele cu defecte de citire rămân accesibile prin [registrul din soplang-nlu](https://github.com/ml-circuits-research/soplang-nlu/blob/main/known-failures.md).

Pagina publică etichetează sursa fiecărui mesaj în istoric. Direct execută operația editorului. Translated, vocea și tastatura trec prin model pentru textul obișnuit. Atenție la modelele publice vechi. În testul de browser, o cerere de aranjare a golit tabla cu toolVSS și o formulare diferită a produs același efect cu toolLLM. Se poate reveni din Direct cu Undo.

## Actualizarea din 16 decembrie

* [Corecția publicată](experiments/editor/selection/README.md) păstrează ordinea obiectelor și vocabularul fiecărui model. Din 92 de aranjări în coloană, wireVSS rezolvă acum 92 față de 8, iar toolVSS 92 față de 9. Au rămas 3, respectiv 0 modificări nesolicitate din 3.459. Aceste rezultate sunt măsurate local. Pe pagina publică am verificat toate cele șase ordini pentru Client, API și Cache.
* [Setul comun următor](https://github.com/ml-circuits-research/sop-llm-dataset/tree/a5083987a5882a94c7d9c37ac15ea7f10d420373/dataset/assistant/editor-v2) aduce 98.237 de cereri de antrenare, cu un total de 345.324. Toate cele 370.865 de cereri din cele trei partiții trec reexecuția și schema.
* [Rezultatele noilor antrenări](experiments/editor/revision/README.md) arată un câștig la gesturi. Ambele modele reproduc 12/12 în Chromium. Pe formulări diferite, wireVSS rezolvă 734/736 mutări și 581/650 redimensionări. toolVSS obține 692/736 și 538/650. Ambele inversează numele utilizatorului și asistentului în 92 de variante ale aceleiași prezentări. toolLLM a rezolvat toate cele 552 de cereri din acest modul.
* [Arhivele candidate](models/editor/revision) sunt separate. Următoarea problemă este păstrarea rolurilor când propoziția e reformulată. Pentru evaluare trebuie separate memoria și efectul local al fiecărei comenzi. Cele două modele au făcut corect 368/368 de editări într-o stare care avea deja numele inversate.

## Prima comparație, înaintea corecțiilor

[Rezultate, intervale și comenzi](experiments/editor/results.md) · [Protocol](experiments/editor/protocol.md) · [30 de replici pentru evaluare oarbă](experiments/editor/blind.md) · [Date comune](https://github.com/ml-circuits-research/sop-llm-dataset/tree/f6a3168a8411a9848c586544add64898fca03922/dataset/assistant/editor-v1)

| Ce am cerut modelelor | toolVSS | wireVSS | toolLLM |
| --- | ---: | ---: | ---: |
| Să rezolve cererea, din 8.137 | 86,4% | 89,0% | 94,2% |
| Să rezolve toate etapele unei conversații reformulate, din 128 | 57,8% | 64,8% | 69,5% |
| Să aleagă categoria de replică din date, din 2.030 | 62,3% | 65,2% | 77,2% |
| Să evite orice modificare la cele 32 de încheieri sau cereri în afara domeniului | 27 | 25 | 28 |
| Greutăți comprimate pentru browser | 2,14 MB | 4,02 MB | 183,67 MB |

Pe testul comun toolLLM este mai precis. Pe cele 128 de dialoguri, diferența sa față de wireVSS poate fi explicată și prin variația eșantionului. Naturalitatea replicilor rămâne de evaluat. Testul comun conține doar 514 sesiuni cu două cereri, restul având una singură.

## Cum s-a făcut comparația

Am verificat cele 268 de fișiere CSV comprimate cu replici, după amprentele din manifeste. Fiecare are cel mult 1.000 de linii cu antet. Reexecuția a trecut pentru toate cele 263.055 de cereri. Datele cuprind 247.087 pentru antrenare, 7.831 pentru selectarea epocii și 8.137 pentru test. La antrenare sunt 58.244 de cereri cu mai multe apeluri. [Surse și distribuții](experiments/editor/dataset.json).

toolVSS și wireVSS citesc firele de sintaxă și pot folosi rezultatul unui apel pentru alegerea următorului. toolLLM folosește FunctionGemma 270M ajustat pe text, dialog și descrierea tablei. Propune un program întreg. Fiecare referință trebuie să existe când îi vine rândul la execuție. Toate trei folosesc aceleași unelte. Datele cu poziții de cuvinte și prototipul FLAN au fost retrase înainte de acest experiment.

## Verificările anterioare din demo

În [versiunea publicată](https://github.com/ml-circuits-research/nlu-demo/commit/2978b7d) toate trei au executat comanda dublă de mărire și colorare, au adăugat o stea și au mutat Cache sub API. După aceste operații, wireVSS și toolLLM au redat numele Mia. toolVSS a vorbit despre sine. Din cele 422 de probe cu nume, 382 sunt salvări, 22 cer reamintirea unei valori și 18 întreabă fără o valoare salvată.

În Direct, gesturile apelează uneltele cu valori furnizate din interfață. În Translated, modelul primește o descriere în engleză. O copie separată calculează efectul direct pentru comparație. Istoricul păstrează diferențele. Nu există o corecție ascunsă după predicție. [Cele 72 de încercări finale](experiments/editor/gesture-language.csv) au dat aceleași rezultate local și pe GitHub Pages.

Am reparat păstrarea semnului numerelor întregi în rVSS și categoria numerică în modelele pe fire. La coordonate absolute toolVSS și wireVSS au trecut de la 5 la 8 mutări corecte din 8. toolLLM a rămas la 5. Cu distanțe relative toate au ratat poziția exactă la 8 din 8 mutări și geometria la 4 din 4 redimensionări. Aceste probe de diagnostic au fost adăugate după antrenare.

## Arhivare

Din 141 de directoare de experimente rămân două active, editor și diagram_dialogue. Celelalte 139 sunt în [arhivă](archive/README.md), alături de strategiile retrase, teste, modele și documente. [Planul anterior](https://github.com/ml-circuits-research/sop-wireVM/blob/44d8f89d/PLAN.md) și istoricul Git rămân disponibile.

Comanda `npm test` a validat 56 de circuite de editor în SOP World. Cu `python experiments/editor/parity.py` și `node experiments/editor/parity.mjs` am verificat reexecuția și ambele modele pe fire pe 200 de cereri. Rezultatele Python și JavaScript au coincis în toate cazurile, inclusiv refuzurile.
