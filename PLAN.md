# Asistentul cu editor · ce funcționează și ce lipsește

Cele trei modele au încheiat antrenarea și comparația. Sunt publicate în [demo](https://ml-circuits-research.github.io/nlu-demo/). toolVSS este implicit. Se poate trece în Settings la wireVSS sau toolLLM. Toate produc apeluri SOP. Executorul face modificările și formulează răspunsurile.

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

## Ce am verificat în demo

În [versiunea publicată](https://github.com/ml-circuits-research/nlu-demo/commit/2978b7d) toate trei au executat comanda dublă de mărire și colorare, au adăugat o stea și au mutat Cache sub API. După aceste operații, wireVSS și toolLLM au redat numele Mia. toolVSS a vorbit despre sine. Din cele 422 de probe cu nume, 382 sunt salvări, 22 cer reamintirea unei valori și 18 întreabă fără o valoare salvată.

În Direct, gesturile apelează uneltele cu valori furnizate din interfață. În Translated, modelul primește o descriere în engleză. O copie separată calculează efectul direct pentru comparație. Istoricul păstrează diferențele. Nu există o corecție ascunsă după predicție. [Cele 72 de încercări finale](experiments/editor/gesture-language.csv) au dat aceleași rezultate local și pe GitHub Pages.

Am reparat păstrarea semnului numerelor întregi în rVSS și categoria numerică în modelele pe fire. La coordonate absolute toolVSS și wireVSS au trecut de la 5 la 8 mutări corecte din 8. toolLLM a rămas la 5. Cu distanțe relative toate au ratat poziția exactă la 8 din 8 mutări și geometria la 4 din 4 redimensionări. Aceste probe de diagnostic au fost adăugate după antrenare.

## Prioritate propusă pentru următoarea antrenare

1. Permitem instrumentelor să primească distanțe pe fiecare axă și variații de dimensiune cu marginea fixă explicită. Acum comanda direcțională folosește un pas de grilă. Direcția corectă singură nu poate produce o deplasare de 42 de pixeli.
2. Construim o extensie a setului comun prin executarea comenzilor, inclusiv săgeți cu mai multe destinații posibile, redimensionări și corecturi. În [auditul săgeților](experiments/editor/edge-coverage.csv) niciunul dintre cele 7.333 de apeluri de etichetare a unei săgeți existente nu avea de ales între mai multe săgeți. [Acoperirea pe apel](experiments/editor/operator-coverage.csv) arată și raritatea exemplelor de export și ștergere a graficului.
3. Separăm de la început formulările, obiectele și combinațiile de gesturi pe care le testăm. Măsurăm după fiecare comandă deplasarea, dimensiunile, legăturile, modificările nesolicitate și starea dialogului. Folosim un test nou pentru progres. Păstrăm probele deja văzute ca verificări de regresie.

## Arhivare

Din 141 de directoare de experimente rămân două active, editor și diagram_dialogue. Celelalte 139 sunt în [arhivă](archive/README.md), alături de strategiile retrase, teste, modele și documente. [Planul anterior](https://github.com/ml-circuits-research/sop-wireVM/blob/44d8f89d/PLAN.md) și istoricul Git rămân disponibile.

Comanda `npm test` a validat 56 de circuite de editor în SOP World. Cu `python experiments/editor/parity.py` și `node experiments/editor/parity.mjs` am verificat reexecuția și ambele modele pe fire pe 200 de cereri. Rezultatele Python și JavaScript au coincis în toate cazurile, inclusiv refuzurile.
