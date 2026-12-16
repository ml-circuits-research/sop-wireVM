# Asistentul cu editor · comparația pe date comune

La cererea proprietarului, toolLLM folosește FunctionGemma 270M cu text și context. toolVSS și wireVSS folosesc firele cititorului. Toate trei învață aceleași apeluri SOP, pot cere mai multe acțiuni într-o replică și folosesc același executor. Datele cu poziții de cuvinte și prototipul FLAN au fost retrase înainte de acest experiment.

[Protocol](experiments/editor/protocol.md) · [Executor și limite](experiments/editor/README.md) · [Rezultatele pregătirii](experiments/editor/dataset.json) · [Date comune](https://github.com/ml-circuits-research/sop-llm-dataset/tree/f6a3168a8411a9848c586544add64898fca03922/dataset/assistant/editor-v1)

| Etapă | Rezultat până acum |
| --- | --- |
| Editor Python | 46 tipuri de apel, inclusiv dialog, verificare și oprire. 27 circuite de control. 393 teste trecute |
| Date | 247.087 replici de antrenare, 7.831 dezvoltare, 8.137 test. 61.847 replici au mai multe apeluri |
| Verificare | Toate cele 263.055 de rânduri au trecut reexecuția și verificarea SOP. Nicio cerere normalizată comună între împărțiri |
| Modele | toolVSS și wireVSS sunt antrenate și evaluate. FunctionGemma continuă antrenarea pe aceleași 247.087 replici |

Cele mai multe comenzi de desen sunt simulate. Scenele WebMeet sunt reconstruite. Etichetele de conversație sunt aproximative. Scorul de selecție al apelurilor nu stabilește naturalețea conversației. Proba separată cu 128 de dialoguri rămâne pentru comenzi reformulate, corecturi și clarificări. Arhivarea din review se tratează separat, după verificarea dependențelor celor trei strategii.

## Execuție fără corectarea pașilor de către evaluator

| Măsură | toolVSS | wireVSS |
| --- | ---: | ---: |
| Reușită pe cele 8.137 de cereri | [7.031 (86,4%)](experiments/editor/toolVSS-test-report.json) | [7.244 (89,0%)](experiments/editor/wireVSS-test-report.json) |
| Toate cererile dintr-o sesiune, din 7.623 | 6.517 | 6.730 |
| Cereri cu mai multe apeluri, din 1.783 | 1.568 | 1.655 |
| Utilizează rezultat intermediar, din 1.124 | 1.016 | 1.037 |
| Categoria socială, din 2.030 | 1.265 | 1.323 |
| Modificări nesolicitate, din 3.459 | 0 | 3 |
| Refuzuri fără răspuns semantic, din 8.137 | 164 | 136 |
| Dialoguri reformulate, toți pașii corecți din 128 | 74 | 83 |
| Clarificarea potrivită în proba separată, din 48 | 24 | 24 |
| Modificări nesolicitate în proba separată, din 32 | 5 | 7 |
| Arhivă de browser | [2,14 MB](models/editor/toolVSS.zip) | [4,02 MB](models/editor/wireVSS.zip) |

Selecția apelurilor pare mai bună la wireVSS. Ambele pierd multe dialoguri la reformulare. Dintre sesiunile testului comun, doar 514 au mai mult de o replică. Exportul și ștergerea graficului au câte o singură demonstrație în datele de antrenare și dezvoltare la un loc. Avem prea puține exemple ca să susținem că modelele cunosc bine aceste cereri. [Comenzi și verificarea în JavaScript](experiments/editor/README.md).

## Verificare pe pagina publică

[Versiunea publicată](https://github.com/ml-circuits-research/nlu-demo/commit/e7ce53dd771d46b65dc730205da8d0947c12c097) a trecut în Chromium comenzile cu două apeluri, schimbarea formei unui obiect nou, mutarea, anularea, refacerea și consultarea catalogului. Ambele modele au salvat numele din dialogul verificat. La întrebarea următoare wireVSS a cerut numele memorat, iar toolVSS a ales să vorbească despre sine.

Din 422 de cereri cu nume, 382 sunt salvări și doar 22 cer reamintirea unei valori date mai devreme. Alte 18 întreabă fără o valoare salvată. [Tabelul complet](experiments/editor/operator-coverage.csv) arată și cele patru operații fără exemple în testul de 8.137 de cereri. Citirea catalogului prin butoane este directă. Când scrii întrebarea în chat, alege modelul.

## Istoric · demo-ul mixt anterior


[Demo public](https://ml-circuits-research.github.io/nlu-demo/?mode=toolVSS) · [Versiunea publicată](https://github.com/ml-circuits-research/nlu-demo/commit/43103640fcb752a32dddd640c90cb7c39731adce) · [ZIP mixt](models/toolVSS/drawing-chat.zip) · [Datele antrenării](experiments/diagram_dialogue/drawing-chat.json)

**Decizia proprietarului după pilot.** „Fă un model care e antrenat și pe desen și pe răspunsuri de text […] evaluarea o facem apoi.” Am păstrat rezultatele de mai jos ca istoric pentru desenatorul separat. Nu avem încă un scor de calitate pentru varianta mixtă.

Modelul vede aceeași tablă, citirea SOP, căutarea și clarificarea deschisă. La fiecare alegere, 42 de acțiuni de dialog concurează cu operațiile permise pe desen. O singură funcție învățată acordă scorurile. O intervenție socială păstrează întrebarea deschisă și lasă tabla intactă. O editare este aplicată numai după verificarea scenei și a SVG-ului. Interpretarea cererii poate fi greșită chiar dacă SVG-ul este valid.

- **Antrenare** pe 55.528 de situații de decizie din traseele de desenare și 52.700 de intrări verbale. Acestea din urmă cuprind 51.050 de exemple sociale, 870 despre asistent și 780 de cereri CLINC din antrenare. Cele 5.208 întreruperi sunt incluse în cei 52.700. Asocierea mesajului social cu o stare de desen este simulată, fără a pretinde că avem conversații mixte reale. Modelul nu a primit replica așteptată la intrare.
- **Ieșire verbală** prin instrumente de salut, rămas-bun, confirmare, reacție, întrebare și prezentare. Alegerea categoriei este învățată. Cele 197 de formulări provin din [banca de replici](experiments/e53_chat/bank.csv) cu [descrierea capabilităților demo](worlds/dialogue/board-persona.csv). Fiecare are o citire rVSS verificată. Formulările aceleiași categorii se folosesc pe rând. Răspunsurile la operații descriu rezultatul editorului. Lipsesc memoria conversațională generală și generarea liberă.
- **Model** cu 1.275.465 coeficienți, inclusiv 1.024 de coordonate VSA, 16.384 de indicii de context pe 63 de acțiuni și 242.249 ponderi de argument. Un singur softmax, L-BFGS pe GPU, 45 de iterații. Ponderile de context sunt cuantizate pe 8 biți la export. ZIP de 3.219.319 octeți. Cititorul și datele lui se încarcă separat.
- **Verificare de funcționare** pe pagina publică în Chromium cu rVSS. „Draw an arrow from the blue node.” → „Which node should the arrow point to?” → „Thanks!” → „You're welcome.” → „To API.” → „Client → API.” Au funcționat etichetarea, Undo, Redo, exportul SVG și o tablă inițial goală. [Testul executat](https://github.com/ml-circuits-research/nlu-demo/blob/4310364/tests/drawing-browser.mjs). Detaliile de reproducere sunt în [browser](browser/README.md).

## Rezultate anterioare · doar desen

**63 din 128 de dialoguri încheiate corect (49,2%)** cu date extinse. Pe aceleași cereri, Qwen4 local a rezolvat 94 (73,4%). Cele două antrenări aprobate sunt încheiate.

| Rezolvări | Toate | Verbe noi | Perechi | WebMeet | Fără editare |
|---|---:|---:|---:|---:|---:|
| Reper lexical | 0/128 | 0/32 | 0/32 | 0/32 | 0/32 |
| Qwen4 | 94/128 | 29/32 | 23/32 | 20/32 | 22/32 |
| toolVSS cu roluri și date inițiale | 60/128 | 28/32 | 16/32 | 16/32 | 0/32 |
| toolVSS cu roluri și date extinse | 63/128 | 24/32 | 14/32 | 14/32 | 11/32 |

**Concluzie.** Diferența de +2,34 puncte procentuale are intervalul de 95% de la −6,40 la +11,11. Datele suplimentare au îmbunătățit oprirea, dar la dialogurile încheiate cu o editare reușita a scăzut de la 60/96 la 52/96. Dintre cele 19 mesaje fără editare la care a ajuns modelul extins, 6 au schimbat desenul. Nu există câștig general demonstrat. Oprim antrenările. Proprietarul a cerut ulterior un demo pentru evaluare proprie, fără o nouă variantă a politicii.

[Raport și reproducere](experiments/diagram_dialogue/wording-report.md) · [Dialoguri cu SVG](experiments/diagram_dialogue/wording-examples/) · [Confuzii între operații](experiments/diagram_dialogue/operation-confusions.csv) · [Date verificate](https://github.com/ml-circuits-research/sop-llm-dataset/tree/13b04795/dataset/toolVSS/diagram-wording-v1)

| Ajutor din soluția privată | Date inițiale | Date extinse |
|---|---:|---:|
| Niciunul | 60 | 63 |
| Operația de editare sau oprirea | 76 | 70 |
| Argumentele editării | 83 | 79 |
| Căutarea și alegerea obiectelor | 60 | 63 |
| Clarificarea corectă | 65 | 85 |
| Redarea fără respingeri, deja realizată | 60 | 63 |

La 24 de clarificări modelul extins cere sursa săgeții când lipsește destinația. Totuși, toate lipsurile din test sunt de același fel. Nu putem lua 85 drept dovadă a unei metode generale. Nicio variantă suplimentară nu a fost încercată.

## Ce trebuie știut dinainte

**Operațiile executabile trebuie declarate.** Avem nevoie de contract, implementare și exemple pentru alegere. Nu trebuie enumerate toate formulările. Transferul la un tool nou încă nu a fost măsurat. **Nu putem lega încă toate constrângerile** dintr-o conversație.

| Legătură | Exemplu | Stare și ce lipsește |
|---|---|---|
| Obiect și valoare explicite | „Make cake red” | Disponibil prin referință și valoare |
| Obiect după culoare | „the blue node” | Căutare disponibilă, întrebarea de dezambiguizare poate greși |
| Rezultatul unui pas anterior | „Redirect that arrow to Delta” | Se poate referi la o săgeată existentă. Alegerea între mai multe săgeți nu a fost antrenată |
| Răspuns la o întrebare | „To Delta” | Poate lega răspunsul de câmpul cerut. Mai sunt necesare exemple echilibrate de roluri |
| Mai multe cuvinte unite de cititor | „Swap the name Panel for West” | Cititorul trebuie să separe numele și relația |
| Constrângere relativă | „Same colour as Delta” | Lipsește citirea proprietății sursă ca argument reutilizabil și antrenarea compunerii |
| Preferință persistentă | „Keep databases on the left” | Lipsesc domeniul de valabilitate, păstrarea și verificarea regulii |
| Mai multe modificări simultane | „Add X and connect it to Y” | Lipsește descompunerea în scopuri și verificarea lor împreună |

## Alegerea operației din formulări noi · predicție consemnată înaintea antrenării

**Măsura principală devine numărul de dialoguri încheiate corect pe testul nou.** Un dialog include cereri formulate diferit la fiecare pas, iar o intervenție care nu cere o editare trebuie să lase desenul intact. Raportăm separat perechile cu aceeași distribuție a numelor, familiile cu verbe noi, comenzile WebMeet și mesajele fără editare. Cele 96 de sarcini din pilot rămân martor.

Predicție înainte de măsurare. Cu rolurile cititorului și fără regula majusculei, dar cu datele vechi, mă aștept să persiste confuziile între operații. Aceeași politică antrenată și pe cereri variate ale clientului local ar trebui să rezolve mai multe dialoguri întregi și să modifice mai rar desenul când nu i se cere. Mă aștept ca verbele complet noi să rămână dificile.

Urmăm [reviewul aprobat](review-feedback.md). Publicăm selecția, amprentele și procedura înainte de cele două antrenări. Qwen4 scrie doar mesaje de client la construcția datelor. Ca reper separat alege operații pe același test, fără acces la ținte. Nicio modificare a politicii după scoruri.

[Protocolul nou și amprenta](experiments/diagram_dialogue/wording.md) · [128 de sarcini fixate](experiments/diagram_dialogue/wording-test.csv) · [Verificarea meniului înainte de învățare](experiments/diagram_dialogue/menu-audit.json)

La verificarea fără antrenare pe cele 1.124 de exemple vechi, acțiunea corectă este oferită în 1.124. În 844 există și o opțiune de nume „Thanks” (423) sau „I” (421). Acesta este costul oferirii tuturor valorilor. În toate cele 423 de cazuri „Thanks” stă în fragment separat cu rolul discourse, fără legătură de argument cu verbul. Nu lipsește nicio valoare solicitată. Nu am găsit aici o eroare de semnalat în soplang-nlu. Verificare cu `python "$DD/menu_audit.py"`.

## Pilotul anterior · rezultat de control

**Măsura principală este procentul de sarcini rezolvate integral.** Din toate sarcinile de test fixate înainte, câte se termină cu exact modificările cerute, fără alte modificări și cu un SVG care trece verificarea vizuală? O oprire prematură, o citire eșuată sau un desen lipsă rămân în numitor.

| Moment | toolVSS | Program simplu | Qwen4 local |
|---|---:|---:|---:|
| Înainte de exemple de desen | 2/96 (2,1%) | 2/96 (2,1%) | 71/96 (74,0%) |
| După cele 20 de dialoguri inițiale | 89/96 (92,7%) | 2/96 (2,1%) | 71/96 (74,0%) |
| După 4.010 valide din 4.096 propuse | 96/96 (100%) | 2/96 (2,1%) | 71/96 (74,0%) |

**WebMeet, probă separată de transfer. Doar 351/1.124 (31,2%) rezolvate integral.** Ultima cerere e originală. Contextul este reconstruit. Pe această probă am rulat doar modelul mare al pilotului. Alegerea operației greșite explică 763 din cele 773 de eșecuri.

[Raport, comenzi și intervale](experiments/diagram_dialogue/) · [Exemple cu SVG](experiments/diagram_dialogue/examples/) · [Datele publicate](https://github.com/ml-circuits-research/sop-llm-dataset/tree/df25389de15eb4bcef1225c4424ccac8a3a184b3/dataset/toolVSS/diagram-dialogue-v1)

**Decizia din pilotul inițial, între timp luată.** Propun ca următorul pas să fie învățarea separării operației și obiectelor cerute de restul frazei, cu formulări contrastive și verificarea desenului prin execuție. Fără o listă de excepții pentru cuvinte de politețe. Această alegere e reutilizabilă în dialog și la alte tooluri.

[Regulile aprobate de proprietar](review-feedback.md#reguli-de-lucru-întâi-tot-drumul-apoi-bucățile) · [Protocol și împărțiri fixate înainte de măsurare](experiments/diagram_dialogue/protocol.md) · [Contracte](schemas/tools/drawing.sop) · [Istoricul](experiments.md) · [Planul anterior](https://github.com/ml-circuits-research/sop-wireVM/blob/45128b36787c3eeec1908797d28bab34e0bbd4e1/PLAN.md)

## Ipotezele și propunerea de pornire

Un editor local. Omul scrie în chat și vede în dreapta desenul actualizat. Primul pas cuprinde o sarcină întreagă, în mai multe replici. **Înainte de măsurare**, mă aștept ca învățarea din dialoguri reușite să crească proporția de desene terminate, fiindcă modelul poate învăța când să ceară o informație și cum să folosească răspunsul pentru a continua.

La întrebarea proprietarului despre volum am extins lotul înainte de primele scoruri. Mă aștept ca exemplele mai diverse să crească rezolvările integrale față de 20, inclusiv cu formulări noi. Lotul de test rămâne identic.

Exemplu de interacțiune dorită, în afara probei măsurate care permite o singură editare per cerere. Desenul conține API, Cache și DB. Doar Cache este albastru.

| Omul | Ce ar trebui să se întâmple |
|---|---|
| „Pune API și DB într-un grup numit Backend.” | Creează grupul, verifică desenul și păstrează Cache în afară. |
| „Trage o săgeată din nodul albastru.” | Caută după culoare, găsește Cache și întreabă „Către ce nod?” |
| „Spre API.” | Folosește sursa găsită anterior și destinația abia primită. Desenează Cache → API. |
| „Nu, spre DB. Pune pe săgeată eticheta read.” | Corectează aceeași săgeată, păstrează grupul și verifică desenul final. |

Repetăm cererea cu alt nod albastru și cu două noduri albastre. Schimbarea rezultatului căutării trebuie să schimbe acțiunea sau să provoace o clarificare. O secvență fixă de apeluri nu poate rezolva corect toate versiunile.

## Cine face ce

- **Editorul** păstrează în memorie obiectele, legăturile, grupurile, stilurile și pozițiile. Identificatorii rămân stabili la redenumire. Produce un SVG determinist. Nu depinde de `w.diagram` sau `w.drawing` și nu copiază întregul desen în fire.
- **Cititorul soplang-nlu** produce circuitele de sintaxă. Modelul alege următorul apel `tool.call` și argumentele prin referințe declarate în `tool.param`. Vede numai istoricul public, referințele relevante și efectele propriilor apeluri. Păstrează sursa valorilor, întrebările deschise și obiectele la care se referă corecturile.
- **Toolurile** caută obiecte, creează, leagă, mută, redenumesc, modifică proprietăți, șterg și grupează. Calculează dimensiunile, locul liber și traseele săgeților. Vocabularul desenului stă într-un catalog declarat. După fiecare apel, modelul vede rezultatul și decide cum continuă. La ambiguitate păstrează desenul intact.
- **Verificatorul** citește SVG-ul produs. Verifică textul, contrastul, încadrarea, distanțele, grupurile și capetele și traseele săgeților. Asistentul poate remedia o problemă înainte să confirme schimbarea. Arbitrul compară separat rezultatul cu scopul privat. Pozițiile rămân libere dacă omul nu le-a impus.

## Cum luăm decizia

1. Publicăm înainte de măsurare protocolul, bugetele, criteriile vizuale și împărțirile cu amprente. Fiecare sarcină cere mai multe editări, un rezultat intermediar necesar și o clarificare sau corectură. Separăm familiile de scopuri, numele și formulările. Toate cele trei variante primesc aceleași tooluri și condiții. Qwen4 poate formula cereri de test și servește separat drept reper. Niciun LLM în produs, la etichetare sau la arbitraj.
2. Învățăm din execuții complete. Din aceeași stare încercăm acțiuni alternative și rulăm până la capăt. În prima probă calculăm dacă există cel puțin o continuare în buget care rezolvă întreaga sarcină, prin execuție. O alegere primește credit doar dacă are o asemenea continuare. Acceptăm toate soluțiile echivalente. Scopul privat rămâne la client și arbitru.
3. Publicăm tabelul, câteva conversații întregi cu SVG, apeluri și prima abatere. Separăm obiectul, direcția sau proprietatea greșită, lipsa acțiunii, întrebarea inutilă, defectul vizual și oprirea prematură. Pentru fiecare componentă înlocuim doar rezultatul ei cu unul corect și rulăm restul dialogului. Raportăm schimbarea scorului principal. **Ne oprim aici pentru decizie.**
4. În continuare alegem doar componenta cu cel mai mare câștig demonstrabil. Înainte scriem aici predicția, după scriem rezultatul. O singură încercare, apoi oprire. La un câștig mic sau cu interval de încredere care include zero, nu încercăm variante succesive.

**Starea actuală.** Avem [13 contracte verificate](tools/check-drawing-contract.mjs), [editor local](wirevm/tools/drawing_scene.py), [verificator SVG](wirevm/tools/drawing_check.py) și [o sesiune interactivă](experiments/diagram_dialogue/draw.py). La o eroare vizuală editarea este anulată. Nu există încă reparare automată. Cererile măsurate sunt în engleză, cu nume de un cuvânt. Doar un subset al operațiilor din catalog a fost exersat. Citirile și confirmările sunt realizate prin tooluri, iar alegerea căutării, întrebării și editării este învățată. În testul controlat, după ascunderea obiectelor găsite, reușita integrală a scăzut de la 96/96 la 28/96, cu zero perechi rezolvate în ambele configurații. Diferența între 4.010 și 20 de dialoguri este +7,29 puncte procentuale, cu interval de 95% de la +1,04 la +14,58. Lotul mărit include și mai multe formulări. Nu continuăm experimentele SGD. Păstrăm [chatul existent](wirevm/tools/chat.py) și [lista problemelor de citire](https://github.com/ml-circuits-research/soplang-nlu/blob/main/docs/handoffs/wirevm-readers.md).

Ulterior verificăm întrebările despre desen, conversația fără editări accidentale și un tool complet nou pentru grafice la 0, 5, 20 și 100 de exemple. [Comparația sintaxă–cuvinte](experiments/service_dialogues/syntax.md) și publicarea în demo așteaptă decizii separate. Comenzile proprietarului din demo rămân test independent.

## Verificare separată pe comenzi WebMeet

Înaintea rulării, mă aștept ca programul învățat să păstreze editările anterioare mai ușor la o schimbare de culoare decât la o legătură între două obiecte numite, pe care nu a exersat-o direct. Folosim 1.124 de cereri originale în [dialoguri reconstruite](experiments/diagram_dialogue/protocol.md), separat de cele 96. Păstrăm webmeet-dataset intact.

Diagnostic după prima măsurare. La 351 din 1.124 pe WebMeet mă aștept ca înlocuirea exclusiv a operației cu cea corectă să recupereze mai multe desene decât înlocuirea argumentelor. Am văzut „Thanks” luat drept nume de grup. Rulez aceleași intervenții separate ca la setul principal, fără a antrena sau modifica politica.

Rezultat. Diferența între comenzi de culoare și conexiuni a fost mică, 30,4% față de 29,5%. Pe WebMeet, când arbitrul a indicat exclusiv operația corectă, modelul a terminat 1.101/1.124 (98,0%). Indicarea exclusiv a argumentelor, a referenților sau a clarificării potrivite a lăsat rezultatul la 351. Aceste reluări folosesc soluția pentru diagnostic. Toate cele 423 de cereri încheiate cu „Thanks!” au eșuat. Modelul a tratat „Thanks” drept nume. Nicio schimbare de politică după măsurare.
