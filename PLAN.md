# Asistentul cu editor · ce funcționează și ce lipsește

[Demo-ul public](https://ml-circuits-research.github.io/nlu-demo/) pornește cu toolVSS. [Deschide toolLLM](https://ml-circuits-research.github.io/nlu-demo/?mode=toolLLM) sau alege wireVSS din Settings. Am verificat toate cele trei moduri direct pe GitHub Pages la [64e8354](https://github.com/ml-circuits-research/nlu-demo/commit/64e8354).

[Probleme deschise și exemple reproductibile](open-issues.md) · [Comparația dialogului cu desen](experiments/editor/dialogue/comparison/)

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
