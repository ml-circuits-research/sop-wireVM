# Asistentul cu editor · comparația pe date comune

La cererea proprietarului, toolLLM folosește FunctionGemma 270M cu text și context. toolVSS și wireVSS folosesc firele cititorului. Toate trei învață aceleași apeluri SOP, pot cere mai multe acțiuni într-o replică și folosesc același executor. Datele cu poziții de cuvinte și prototipul FLAN au fost retrase înainte de acest experiment.

[Protocol](experiments/editor/protocol.md) · [Executor și limite](experiments/editor/README.md) · [Rezultatele pregătirii](experiments/editor/dataset.json) · [Date comune](https://github.com/ml-circuits-research/sop-llm-dataset/tree/f6a3168a8411a9848c586544add64898fca03922/dataset/assistant/editor-v1)

| Etapă | Rezultat până acum |
| --- | --- |
| Editor Python | 46 tipuri de apel, inclusiv dialog, verificare și oprire. Testele curente sunt raportate mai jos |
| Date | 247.087 replici de antrenare, 7.831 dezvoltare, 8.137 test. 61.847 replici au mai multe apeluri |
| Verificare | Toate cele 263.055 de rânduri au trecut reexecuția și verificarea SOP. Nicio cerere normalizată comună între împărțiri |
| Modele | toolVSS și wireVSS sunt antrenate și evaluate. FunctionGemma continuă antrenarea pe aceleași 247.087 replici |

Cele mai multe comenzi de desen sunt simulate. Scenele WebMeet sunt reconstruite. Etichetele de conversație sunt aproximative. Scorul de selecție al apelurilor nu stabilește naturalețea conversației. Proba separată cu 128 de dialoguri rămâne pentru comenzi reformulate, corecturi și clarificări.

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

## Editorul și arhivarea din 16 decembrie

În [demo](https://ml-circuits-research.github.io/nlu-demo/) alegerea Direct trimite datele gestului la aceleași unelte. Translated descrie gestul în engleză și execută predicția. O copie separată calculează efectul direct pentru comparație. Istoricul include diferențele. În [auditul săgeților](experiments/editor/edge-coverage.csv), niciunul dintre cele 7.333 de apeluri de etichetare a unei săgeți existente nu a avut de ales între mai multe săgeți.

Din 141 de directoare de experimente rămân două active, editor și diagram_dialogue. Celelalte 139 sunt în [arhivă](archive/README.md), alături de strategii retrase, teste, modele și documente. Din vechiul pilot de desenare rămân active datele și codul pentru proba comună. [Planul anterior](https://github.com/ml-circuits-research/sop-wireVM/blob/44d8f89d/PLAN.md) rămâne accesibil. Nu am rescris istoricul Git.

După separare am verificat cu python experiments/editor/parity.py și node experiments/editor/parity.mjs cele 200 de cereri de control. Reexecuția și fiecare dintre cele două modele pe fire au coincis în Python și JavaScript în toate cele 200 de cazuri, inclusiv refuzurile.

Verificarea după mutări a trecut în întregime. Comanda `python -m unittest discover -v -s tests -p 'test_*.py'` a trecut 48 de teste pe citirile locale de control. `npm test` a validat 30 de circuite ale editorului în SOP World. Testul regulilor M0 stă în arhivă. Testul activ al deciziei verifică separat că mașina respectă o condiție dată.
