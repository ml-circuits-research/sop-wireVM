# Plan activ · 18 decembrie 2026 · referințele dintre fire

**Ținta proprietarului este spre 90% cereri rezolvate autonom de fiecare model, separat pe dialog și pe desen.** Măsurăm efectul după executarea apelurilor cu starea produsă de model, inclusiv greșelile propagate. Raportăm patru procente, numărătorii și numitorii. Un scor global, copierea programului sau succesul cu prefix impus nu pot înlocui aceste măsuri. Verificăm separat cele 240 de dialoguri mixte de 12 pași și verdictul oamenilor.

## Ce se poate încerca și verifica · 18 decembrie 2026

### Review disponibil · 21:19 CET

[Catalogul celor două modele publice](experiments/world_context/results/review-ce85e76758bfaa5d.csv) · [definiții și verificare](experiments/use_cases/README.md) · [date noi](https://github.com/ml-circuits-research/sop-llm-dataset/tree/c40754ac/dataset/assistant) · [loturile noii comparații](experiments/world_context/results/language-input.json).

**Ce merită verificat independent.** Din 281 de rânduri suprapuse, inclusiv totalul, 56 lipsesc din baza de antrenare și 56 lipsesc din toate cele trei împărțiri de evaluare. Cele două grupuri au 54 de rânduri în comun. Verificați dacă definițiile măsoară ce îi trebuie omului, în special la corecturi, clarificări și două solicitări simultane. Pentru cererile compuse verificați separat intenția, cele două rezultate vizibile și atribuirea persoanei. În testul obișnuit sunt **zero din 28.972** de cereri cu minimum zece schimburi anterioare și peste 100 de fire. Cele 216 probe noi au lumea corectă la începutul cererii. Rămâne de măsurat ce se întâmplă după ce modelul construiește singur aceste istorice.

**Cât din antrenare respectă ambele cerințe.** În demo, toolVSS roles are 0/4.520.175 prezentări lungi și wireVSS steps are 62.931/3.706.033 (1,70%). Pentru noile variante, 79.679/106.641 (74,72%) în continuarea experimentală și 79.679/3.722.781 (2,14%) cumulat cu cele patru treceri inițiale. Volumul cumulat include repetări. Nu avem încă o antrenare majoritar pe istorice lungi de la început. Nu toate istoricele mari sunt conversații naturale. Unele sunt compuse din editări independente și fapte fără legătură. Cititorul este rVSS. Agentul care scrie enunțul și cel care îl verifică alternează pe ambele împărțiri. Evaluarea nu dovedește transfer la un vorbitor independent.

### Rezultate la închiderea rulării gpu-eded163c8c2a

[Comparația pe două cerințe](experiments/world_context/results/joint-paired.csv) · [dezvoltare pe cazuri](experiments/world_context/results/cases-language-dev.csv) · [comenzi](experiments/world_context/README.md#matched-continuation-on-joint-requests). În fiecare pereche, stânga repetă 680 de cereri simple și dreapta le înlocuiește cu cereri duble în aceleași lumi. Ambele includ 1.332 de reformulări simple.

| Model | Ambele răspunsuri din 216 | Efect și text exacte din 216 | Desen din 11.506 | Dialog din 8.197 | Dezvoltare din 20.604 | Sol din 515 |
|---|---:|---:|---:|---:|---:|---:|
| [toolVSS](experiments/world_context/results/paired-language-toolVSS-dev.json) | 95 → 7 | 85 → 7 | 9.650 → 9.373 | 5.330 → 4.700 | 15.464 → 14.612 | [37 → 44](experiments/world_context/results/transfer-language-toolVSS.json) |
| [wireVSS](experiments/world_context/results/paired-language-wireVSS-dev.json) | 38 → 175 | 37 → 174 | 10.691 → 10.565 | 5.537 → 5.312 | 16.978 → 16.704 | [58 → 72](experiments/world_context/results/transfer-language-wireVSS.json) |

La wireVSS, cu starea corectă la intrare, ambele cerințe sunt satisfăcute în 81,02% din cele 216 de cazuri față de 17,59%. Pe cele 173 de formulări absente din extensia de antrenare, 28 → 133. În dezvoltarea autonomă, wireVSS pierde 274 de cereri și toolVSS pierde 852. O singură inițializare. Nu promovăm variantele duble în demo. Varianta simplă wireVSS are 25 de reușite peste versiunea publicată pe dezvoltarea completă, adică 0,12 puncte.

**Stres cu 53 de noduri.** [540 de sesiuni cu aceleași 2.160 de cereri de dialog](experiments/world_context/results/panel-roles.csv), calculate cu reference_panel.py --roles. În coloanele public-to-roles, public înseamnă versiunea anterioară. La toolVSS roles, versiunea din demo, 1.177/2.160 la 8 noduri și numai 3/2.160 la 53. La wireVSS steps, versiunea din demo, 1.046 și 1.058. Ambele politici își continuă propria stare după ce primesc desenul. [Înlocuirea de referințe](experiments/world_context/results/panel-referents.csv) și [prima abatere](experiments/world_context/results/first-referents.csv) provin din reference_panel.py --referents și first_reference.py --referents.

**Date de desen.** [1.776 de propuneri arhivate](https://github.com/ml-circuits-research/sop-llm-dataset/tree/318d4f2e/dataset/assistant/editor-board-proposals-v1), inclusiv cele șase dezacorduri între autor și verificator. Zero admise. Nu există încă verificarea prin executare a acestor comenzi.

### Demo public · ce85e76758bfaa5d

[Demo](https://ml-circuits-research.github.io/nlu-demo/?mode=toolVSS) · [16 modele locale](https://ml-circuits-research.github.io/nlu-demo/model-comparison/) · [versiunea publicată](https://github.com/ml-circuits-research/nlu-demo/commit/915f6d1) · [catalog pe 281 de cazuri pentru fiecare candidat](experiments/world_context/results/review-roles.csv)

| Model | Desen din 14.959 | Dialog din 14.013 | Toate cele 12 ture din 240 | Cereri libere Sol din 515 |
|---|---:|---:|---:|---:|
| [toolVSS roles, public](experiments/world_context/results/roles-toolVSS.json) | 11.532 · 77,09% | 9.592 · 68,45% | 0 | [52 · 10,10%](experiments/world_context/results/transfer-roles-toolVSS.json) |
| [wireVSS steps, public](experiments/world_context/results/test-steps-wireVSS.json) | 12.615 · 84,33% | 8.575 · 61,19% | 0 | [53 · 10,29%](experiments/world_context/results/transfer-steps-wireVSS.json) |
| [wireVSS roles, doar comparație](experiments/world_context/results/roles-wireVSS.json) | 11.879 · 79,41% | 7.463 · 53,26% | 0 | [65 · 12,62%](experiments/world_context/results/transfer-roles-wireVSS.json) |

**Decizie pe dezvoltare.** Pe aceleași 20.604 cereri, toolVSS roles a ajuns la 15.986 față de 15.177 pentru growth, cu +212 cereri de desen și +359 de dialog. WireVSS roles a ajuns la 16.869 față de 16.953 pentru steps. Păstrăm steps. Pe testul obișnuit diferența toolVSS față de growth e de +5,82 puncte la desen și +22,47 la dialog. Comparația cu modelele publicate include și diferențe de antrenare. Rezultatele `native` din ambele fișiere JSON sunt martorii cu aceeași schemă de antrenare, fără observații de rol. Niciun model nu atinge 90% în ambele domenii.

**Ce s-a schimbat.** La fiecare cerere, tool.observe-types poate publica prin fire o legătură între o valoare citită și o categorie posibilă, împreună cu sursa ei. [Contractul](experiments/role-observations/role-job.md) lasă toate alegerile modelului. Meniul are aceleași 66 de operații. PWorker `gpu-d0a387ace3d7` a rulat 904.035 prezentări pe trecere. Curbele autonome sunt toolVSS 11.261 → 15.415 → 15.488 → 15.647 → **15.986** → 15.736 și wireVSS 14.847 → 15.920 → **16.869** → 15.983. Alegem trecerea dinaintea scăderii, cu optimizatorul continuu. Niciunul dintre cele 871.051 de exemple de bază nu trece simultan de 100 de fire de stare și de pragul de zece ture anterioare. Acest experiment izolează indiciul despre rol.

**Limita de generalizare.** Pe 515 cereri din 152 de sesiuni independente generate cu Sol, la toolVSS 44 → 52 și la wireVSS 53 → 65. Ambele intervale de 95% pentru schimbarea pe starea proprie includ zero. Cu starea de referință redată înainte de fiecare cerere, rezultatele sunt 134 → 154 și 140 → 162. Dialogul liber rămâne problema majoră. Refolosirea unor panouri deja consultate nu permite o concluzie despre utilizatori noi.

**Verificare.** [toolVSS](experiments/world_context/results/browser-roles.json) și [wireVSS](experiments/world_context/results/browser-roles-wireVSS.json) coincid cu evaluatorul în Chromium pe câte 54 de cereri în 15 grupuri. Am verificat separat pe GitHub Pages pagina, ambele manifeste, încărcătorul, biblioteca de observații și cele două arhive. În sop-wireVM trec 74 de teste Python, 37 JavaScript și 2 controale de adresare.

### Ediție anterioară · 0603b0aac9ef98fc

| Model public | Desen, 14.959 | Dialog, 14.013 | Sesiuni complete, 240 |
|---|---:|---:|---:|
| [wireVSS steps](experiments/world_context/results/test-steps-wireVSS.json) | 12.615 · 84,33% | 8.575 · 61,19% | 0 |
| [toolVSS growth](experiments/world_context/results/test-growth-toolVSS.json) | 10.662 · 71,27% | 6.443 · 45,98% | 0 |

[Catalogul modelelor publicate](experiments/world_context/results/review-public.csv) · [Demo](https://ml-circuits-research.github.io/nlu-demo/) · [Modelele anterioare](https://ml-circuits-research.github.io/nlu-demo/model-comparison/) · [Verificare în Chromium](experiments/world_context/results/browser-growth.json) · [Reproducere](experiments/world_context/README.md)

**Alegere pe toate cele 20.604 cereri de dezvoltare.** În comparația steps → growth, [toolVSS](experiments/world_context/results/paired-growth-toolVSS-dev.json) urcă de la 14.706 la 15.177 (+2,29 puncte, interval 95% între +1,60 și +2,97). [wireVSS](experiments/world_context/results/paired-growth-wireVSS-dev.json) scade de la 16.953 la 16.746 (−1,00 puncte, între −1,79 și −0,19). O singură inițializare, reeșantionare pe sesiuni. Doar toolVSS a intrat în demo. Față de toolVSS public anterior, pe testul comun câștigă 512 desene și pierde 774 cereri de dialog. Selecția pe dezvoltare are acest cost. Cele 28.972 de cereri de test comune au fost consultate repetat și niciuna nu începe cu peste 100 de fire de stare.

**Ce s-a schimbat la antrenare.** În [84.031 de introduceri sintetice](https://github.com/ml-circuits-research/sop-llm-dataset/tree/92a9f51d/dataset/assistant/editor-history-steps-v1) am găsit 2.042 de potriviri cu exemple scurte din steps. Păstrăm cererea, sintaxa, desenul, programul și efectul fiecăreia. Adăugăm starea construită de introducerile precedente. În [catalogul growth](experiments/world_context/results/review-growth.csv), 63.548 din 89.893 de prezentări (70,69%) din continuarea de 352 de actualizări au simultan minimum zece ture anterioare și peste 100 de fire. Proporția privește numai această continuare. 70.681 combină fapte și noduri.

**Dialog în afara tiparelor de antrenare.** Cu starea proprie, pe 515 cereri din 152 de sesiuni simulate cu Sol, [wireVSS](experiments/world_context/results/transfer-growth-wireVSS.json) trece de la 53 la 72, iar [toolVSS](experiments/world_context/results/transfer-growth-toolVSS.json) de la 46 la 44. Cu lumea de referință la fiecare cerere, rezultatele scad de la 140 la 132 și de la 154 la 134. Niciunul dintre aceste teste nu dovedește atingerea țintei în conversații libere.

**Unde se rupe o sesiune lungă.** În [53 de sesiuni sintetice](experiments/world_context/results/long-growth-development.csv), nicio sesiune integral corectă. Izolând [cele 2.184 de afirmații noi](experiments/world_context/results/incremental.csv), wireVSS steps a înregistrat corect și fără modificări colaterale 1.501 din 1.610 cu rol întâlnit la antrenare și 182 din 574 cu rol nou. Pentru toolVSS growth sunt 1.295 și 53. Am pornit prin PWorker `gpu-d0a387ace3d7` [comparația cu informații publice despre roluri](experiments/role-observations/role-job.md) pe cele 904.035 de prezentări ale martorului twice, cu selecție pe dezvoltare. Experimentul este separat de schimbările istoricului.

**Candidați pentru antrenare.** [Istorice pentru referințe](https://github.com/ml-circuits-research/sop-llm-dataset/tree/367927f4/dataset/assistant/editor-reference-inventories-v1) · [acoperire](experiments/world_context/results/inventory.csv). Din 25.699 de variante de sesiuni am păstrat 13.386 cu efectul original verificat în întregime. Acoperă 58.068 de cereri existente, cu 9.438 de texte distincte, inclusiv 1.699 de corecturi cu pronume și 1.941 de alegeri dintre candidați. Aceleași formulări de alegere se repetă mult (52 distincte). Nu folosim ca ținte alternative cazurile unde se schimbă persoana sau apare o ambiguitate. Două familii cu pronume amestecate rămân fără istoric lung compatibil. Această ediție nu intră în cifrele de mai sus.

**Control final.** [wireVSS growth](experiments/world_context/results/test-growth-wireVSS.json) obține 12.462/14.959 la desen și 8.114/14.013 la dialog. Față de steps pierde 153 și 461. Pe toate cele 30.364 de cereri incluzând suplimentul, [wireVSS](experiments/world_context/results/paired-growth-wireVSS-test.json) pierde 600 și [toolVSS](experiments/world_context/results/paired-growth-toolVSS-test.json) câștigă 890. Rezultatul confirmă că aceeași intervenție poate avea efecte diferite. Pe cele 120 de clarificări obișnuite, modelele publicate rezolvă 7 (wireVSS) și 0 (toolVSS). Niciuna dintre cele 373 de prezentări ale acestui caz în fiecare continuare nu avea istoric lung. Testul obișnuit are zero astfel de contexte, indiferent de categorie.

**Următoarea probă cu istorice pentru pronume.** [128 de diagrame construite prin comenzi](https://github.com/ml-circuits-research/sop-llm-dataset/tree/e29a288b/dataset/assistant/editor-board-histories-v1) rezolvă problema celor două familii rămase. [5.614 replici](experiments/world_context/results/boards.csv) din 1.600 de sesiuni au același răspuns și efect după adăugarea desenului. Sunt 2.030 de texte distincte, fără exemple ale proprietarului. Împreună cu istoricele de obiecte avem o pereche exactă pentru 4.882 de prezentări scurte din steps, dintre care 462 cu desen și 4.420 cu inventar. Folosim aceeași inițializare ca la steps, aceleași operații, cereri, etichete, ordine, stare AdamW și număr de actualizări. Schimbăm doar starea anterioară în aceste poziții. Verificăm alegerea fiecărui argument, raportăm corecturi și clarificări separat și selectăm pe dezvoltarea întreagă. Controlul este steps pentru ambele modele. Păstrăm rezultatele testului în afara selecției.

### Conversații întrerupte de editări

[Datele](https://github.com/ml-circuits-research/sop-llm-dataset/tree/e5772352/dataset/assistant/editor-interleaved-v1) · [catalog pe situații](experiments/world_context/results/detours.csv) · [reproducere](experiments/world_context/README.md#interleaved-returns). Executorul comun a verificat 6.027 de reveniri la discuție după 1, 2, 3 sau 10 editări, dintre care 812 alegeri după clarificare și 830 de corecturi. Din cele 50.475 de poziții de antrenare posibile, 26.578 sunt dialog și 23.897 desen. Toate îndeplinesc simultan condițiile de istoric, minimum zece cereri anterioare și peste 100 de fire de stare. Sunt recombinări ale cererilor existente. Avem 50.459 de intrări distincte, dar numai 9.099 de texte normalizate, dintre care 621 la revenire. În familia posesivelor sunt două texte la 770 de reveniri. Nu atribuim acestui lot varietatea unor conversații libere.

**Actualizare înaintea antrenării.** Inițial am prevăzut doar 6.027 de reveniri și 2.698 de editări, câte una pentru fiecare pas ce depășește 100 de fire în cele 128 de desene. Repetarea primei erori pe desenul mare justifică adăugarea a 6.011 prime replici distincte, în ambele variante, înainte de a vedea rezultatele antrenării. Am exclus 16 repetări identice. Totalul este 14.736 de poziții noi peste cele 89.893 din steps, adică 104.629 pe variantă. Comparăm starea originală și contextul lung la operații, identități referite, cereri, sintaxă, ordine, inițializare și buget egale. Măsurăm împreună lungimea, conținutul și intercalarea. Alegem pe efectul autonom pe toate cele 20.604 cereri de dezvoltare.

### Ce ratează modelele din demo după 45 de modificări

[Rezultate, inclusiv intervale pe sesiuni](experiments/world_context/results/panel-public.csv) · [primele erori](experiments/world_context/results/first-public.csv) · [tipuri și ștergeri](experiments/world_context/results/first-public.json). Am folosit toate cele 540 de conversații de dezvoltare cu referințe, 2.160 de cereri de dialog și 269 de selecții. Înaintea fiecărei conversații, executorul pornește fie cu 8 noduri, fie cu 53 de noduri obținute prin 45 de editări. Toate răspunsurile de referință au rămas aceleași. Acest experiment privește o configurație anume, cu comenzi reutilizate în ordine diferită.

| Model | Dialog la 8 noduri | Dialog la 53 de noduri | Conversații integral corecte din 540 |
|---|---:|---:|---:|
| wireVSS steps | 1.046/2.160 · 48,43% | 1.058/2.160 · 48,98% | 164 → 150 |
| toolVSS growth | 744/2.160 · 34,44% | 0/2.160 | 88 → 0 |

La wireVSS, cu desenul inițial, cele 600 de cereri cu pronume produc toate răspunsul și starea corectă când restabilim starea înainte de fiecare cerere. În rularea autonomă, doar 164/600. În toate cele 436 de ratări modelul a ales programul cerut, iar în 365 a și afișat răspunsul corect. Starea era deja diferită. Prima greșeală în cele 376 de conversații incomplete privește categoria în 269 și rolul în 107. De exemplu, pentru „Your rehearsal is on Thursday.” modelul a ales obiect în loc de eveniment și a confirmat totuși corect ziua. Cu desen mare același model rezolvă autonom 154/600.

La toolVSS, pe desen mare, în 536/540 de conversații prima operație a fost ștergerea unui nod, deși toate începeau cu dialog. Evaluatorul autonom aplică propunerea. Demo-ul [cere acordul înaintea ștergerii](experiments/compare/ui/reset-consent.mjs). [Testul tranzacției](tests/js/model-removal.test.mjs) verifică păstrarea desenului și a memoriei la refuz chiar dacă modelul adaugă apoi un răspuns.

### Ce am păstrat din două simulări lungi

[Arhiva de date](https://github.com/ml-circuits-research/sop-llm-dataset/tree/930b34d3/dataset/assistant) · [toate cele 64 de verdicte](experiments/world_context/results/continuations.csv) · [procedura](experiments/world_context/README.md#subscription-pilots-with-32-new-turns-each). Fiecare simulare continuă un proiect cu 11 ture anterioare. AGY și Devin au schimbat rolurile pe două proiecte diferite, prin PWorker. Fiecare citire validă a fost reluată în JavaScript. Din 64 de cereri, 3 au eșuat la citire și 15 la execuție. Din 46 aplicate, la o primă lectură am găsit 16 plauzibile, 27 incomplete sau greșite și 3 incerte. Din 43 de cereri cu ambele condiții de context, 10 sunt plauzibile, iar 6 încap și în fereastra de 256. Rămân separate de comparația de antrenare. Abonamentele nu raportează prețul.

Exemplu din 810be855 la tura 25, toate cele cinci etichete au fost scurtate. La turele 17 și 19, numele vechi și cel nou produceau aceeași valoare. Am [corectat păstrarea parantezei](https://github.com/ml-circuits-research/soplang-nlu/commit/b063a72) și am verificat ambele forme de ghilimele pe CPU cu rVSS. Rămâne [fragmentarea citatelor](https://github.com/ml-circuits-research/soplang-nlu/blob/b063a72/known-failures.md). Toate cele 13 teste de sintaxă trec. Testul separat de trimiteri externe eșuează în soplang-nlu, cele 31 de semnalări sunt în fișiere identice cu cele din 3ff239f1.

### Ce schimbă un istoric bogat la antrenare

Primele două rânduri înlocuiesc 4.882 dintre cele 89.893 de prezentări cu referințe pe desene mari. Următoarele două izolează mai bine ipoteza. Schimbăm doar istoricul pentru aceleași 14.736 de cereri din 104.629. Trecem de la 62.931 la 77.667 de prezentări cu cel puțin 10 ture anterioare și peste 100 de fire publice. În fiecare pereche folosim aceiași părinți, ordine și optimizator. Procentele sunt efecte autonome pe dezvoltare. Ultima coloană este un diagnostic separat cu formulări libere Sol.

| Experiment și model | Desen din 11.506 | Dialog din 8.197 | Total din 20.604, inclusiv 901 suplimente | Sol din 515 |
|---|---:|---:|---:|---:|
| [Înlocuire toolVSS](experiments/world_context/results/paired-referents-toolVSS-dev.json) | 82,86 → 83,55% | 56,37 → 57,46% | 71,37 → 72,09% | 46 → 43 |
| [Înlocuire wireVSS](experiments/world_context/results/paired-referents-wireVSS-dev.json) | 92,62 → 91,27% | 67,54 → 60,27% | 82,28 → 78,66% | 53 → 48 |
| [Istoric toolVSS](experiments/world_context/results/paired-returns-toolVSS-dev.json) | 84,36 → 84,82% | 60,10 → 63,89% | 73,88 → 75,49% | 42 → 47 |
| [Istoric wireVSS](experiments/world_context/results/paired-returns-wireVSS-dev.json) | 91,10 → 92,88% | 68,46 → 65,82% | 82,05 → 81,94% | 52 → 57 |

Pe dialog, istoricul bogat produce la toolVSS 609 câștiguri și 298 de regresii, iar la wireVSS 387 de câștiguri și 604 regresii. Intervalele de 95% pe sesiuni sunt [+2,50, +5,08] și [−3,95, −1,37] puncte. O singură inițializare. Ambele rămân sub perechea publicată pe dezvoltarea completă. [Tabel pe utilizări](experiments/world_context/results/cases-returns-dev.csv) · [Înlocuiri](experiments/world_context/results/cases-referents-dev.csv) · [Procedură](experiments/world_context/README.md#paired-continuation-after-an-interruption).

**Rezultatul înlocuirii pe test.** [Tabel pe situații](experiments/world_context/results/cases-referents-test.csv) · [toolVSS](experiments/world_context/results/paired-referents-toolVSS-test.json) · [wireVSS](experiments/world_context/results/paired-referents-wireVSS-test.json). Pentru ambele modele, termenul de comparație aici este steps. La wireVSS, dialogul coboară de la 8.575 la 6.588 din 14.013 și desenul de la 12.615 la 12.253 din 14.959. La toolVSS dialogul urcă de la 5.935 la 6.432, iar desenul de la 10.352 la 10.637. Rezultatul toolVSS rămâne sub versiunea roles din demo. Fără publicare. Reproducere cu final_check.py pentru fiecare model și argumentul referents, apoi outcomes.py test --referents.

### Două cerințe în aceeași replică · protocol fixat înainte de antrenare

[Date publicate](https://github.com/ml-circuits-research/sop-llm-dataset/tree/c40754ac/dataset/assistant) · [reformulări](experiments/world_context/results/return-language.csv) · [cereri duble](experiments/world_context/results/joint-language.csv) · [rezultate publice](experiments/world_context/results/joint-development.csv). AGY și Devin au alternat redactarea și verificarea în PWorker. Executorul verifică rezultatele și ambele surse. Am păstrat refuzurile pentru audit. În 1.536 de încercări simple avem 1.332 de reformulări eligibile, 873 de texte distincte. În 800 de încercări compuse avem 680 eligibile, 570 de texte distincte. Toate au cel puțin 61 de ture anterioare și peste 100 de fire. Ele continuă sesiuni existente. Numărul de istorice independente e mai mic decât numărul de cereri.

Pe 216 cereri compuse din alte sesiuni de dezvoltare, cu starea corectă la intrare, wireVSS public rezolvă ambele părți în 16 cazuri (7,41%), numai prima în 150, numai a doua în 21. toolVSS public rezolvă doar prima în 9 cazuri și ambele în zero. De exemplu, din 58 de întrebări despre numele ambilor participanți, wireVSS dă doar primul nume în 57 de cazuri. Pentru 43/216 formularea normalizată apare și în noul modul de antrenare. Le raportăm separat. Aceste cereri urmăresc patru situații construite, fără conversațiile proprietarului.

Comparația pornește din trecerea 4 cu ambele modele twice. Aceleași 104.629 de cereri mixed-returns și 1.332 de reformulări simple. În ultimele 680 de poziții, controlul repetă întrebarea simplă originală și varianta nouă cere două lucruri în aceeași lume. Aceleași 106.641 prezentări, dintre care 79.679 cu istoric lung, aceeași ordine, aceleași loturi și stări AdamW. Numărul deciziilor de prezis diferă deoarece noile programe sunt mai lungi. Verificăm toate cele 20.604 de cereri de dezvoltare, separat cele 216 și panoul Sol. Păstrăm criteriul de selecție pe dezvoltarea completă. Măsurăm și câte cereri pierdem, inclusiv la desen.

### Verificări în curs

[Proba pereche cu 540 de conversații de dezvoltare](experiments/world_context/README.md#per-request-comparisons-for-the-referents-and-role-experiments) separă efectul desenului existent de pierderile acumulate în dialog. Verificăm aceeași cerere cu desenul inițial și după 45 de editări. Păstrăm ambele evaluări, cu starea produsă de model și cu starea restabilită înaintea fiecărei cereri. Nicio alegere de model după această probă.

[Costul ferestrei mai mari](experiments/world_context/results/window.json). Pe CPU-ul DGX ocupat, o singură decizie la 255 și la 477 de poziții durează în mediană 123 și 242 ms la toolVSS, 1,03 și 3,65 s la wireVSS. Am folosit 25 de repetări pe fiecare dintre opt prefixe salvate, într-un proces Node cu Wasm. Sunt aceleași scoruri la toate cele opt combinații model–prefix care încap în 256. Extensia wireVSS peste 256 are poziții neantrenate, temporare, doar pentru cronometrare. Păstrăm limita în distribuție până verificăm antrenarea și latența în browser.

### Răspuns la review-ul din 18 decembrie, 19:10

1. Un program de referință per intrare și efect. Pentru meniul extins propun să păstrăm operația singulară pentru obiecte și varianta pe selecție numai pentru mulțimi. Un singur membru cu identitate disponibilă direct intră la singular. Toate întrebările noi se suspendă și se reiau prin familia comună. Pentru aceeași observație cu același efect alegem programul valid cu cele mai puține apeluri, apoi ordinea stabilă a serializării fără identificatorii locali. Efectele incompatibile rămân în raportul de conflicte. Rejucăm fiecare transformare înainte de antrenare. Profilul public al modelelor mici are în continuare 66 de operații.
2. **Contract propus pentru reluare.** O întrebare identificabilă păstrează operația și rolul lipsă prin referințe la declarațiile profilului. Fiecare argument legat păstrează rol, tip, valoare sau identitate stabilă, tură și dovadă. O selecție păstrează lista ordonată și identitățile obiectelor. Reluarea prin `question-resume` sau `question-pick` trece din nou prin contractul operației, validarea candidaților, poarta de dovezi și confirmările de ștergere. Nicio referință către o valoare temporară dispărută. O referință expirată se raportează. Începem cu set, move, rename, fiecare după 0–3 întreruperi, inclusiv Save/Open, anulare și două întrebări simultane. Rămâne o propunere separată de profilul antrenat.
3. În [proba Terra](experiments/expanded/results/terra.json), la `stale-after-delete` profesorul cere permisiune pentru ștergere. Obiectul rămâne pe tablă și întrebarea rămâne valabilă. Este o alegere prudentă care ratează efectul cerut de probă. La `unanswered-user`, `frame-lookup` urmat de `dialog-report` raportează necunoscut fără a salva o întrebare. Ulterior lipsește legătura pentru răspunsul scurt. Trebuie păstrată obligația după raportul necunoscut, inclusiv când utilizatorul revine mai târziu.
4. [Măsurarea ferestrei](experiments/world_context/results/simulated-positions.json) acoperă 5.706 ture din opt module, inclusiv nouă imposibil de citit. Din 5.697 citite, 1.511 au minimum zece schimburi anterioare, 251 au și peste 100 de fire. Aceste 251 provin din numai șase sesiuni. 169 au depășit 256 la cel puțin o decizie. Dintre cele 182 confirmate în acest grup, 119 depășesc 256, 31 depășesc 384 și două depășesc 448. Propun o comparație la 512. Toate deciziile confirmate încap până la 477, dar încercările anulate ajung la 566. Măsurăm costul înaintea promovării. Alternativa, un tool de recuperare selectivă, cere demonstrarea păstrării referințelor necesare. Nicio tăiere a stării.
5. Cele 480 de ținte de selecție și probele scrise pentru Terra (20 și 11) sunt verificări ale contractelor. Urmează cereri libere de selecție și de reluare. Arhivarea se face după închiderea experimentelor, păstrând toate datele și versiunile.

### Protocol consemnat înaintea rulării

### Experimentul growth · învățarea unei afirmații în timpul construirii istoricului

Măsurăm întâi separat fiecare afirmație nouă din cele 53 de sesiuni lungi de dezvoltare. Verificăm proprietarul, rolul, tipul entității, câmpul, valoarea, sursa și eventualele modificări colaterale. Păstrăm în paralel scorul strict al întregii lumi. O afirmație nouă corectă poate coexista cu erori mai vechi.

Rejucăm toate cele 2.048 de istorice sintetice de antrenare. Publicăm separat secvențele, amprentele stării înainte și după fiecare pas și legătura cu replica sursă. Sunt exerciții de înregistrare a unor fapte succesive. Diversitatea dialogurilor libere rămâne o problemă separată.

Pentru comparația cu steps, schimbăm numai lumea dinaintea introducerilor scurte eligibile. Cerem același text, aceeași sintaxă, același program, aceeași tablă inițială și același efect al cererii. Adăugăm strict faptele anterioare dintr-o apariție a aceleiași replici în istorice. Ordinea este deterministă, fără repetiția aceleiași perechi. Păstrăm toate exemplele lungi, celelalte cereri și cazurile fără potrivire sigură. Ambele modele pornesc din aceleași salvări ca la steps, cu același optimizator, loturi și 352 de actualizări. Alegerea rămâne pe toate cele 20.604 cereri autonome de dezvoltare. Raportăm și rezultatele celor 53 de sesiuni. Testul și conversațiile proprietarului nu participă la selecție.

[Demo wireVSS](https://ml-circuits-research.github.io/nlu-demo/?mode=wireVSS) · [Comparație directă](https://ml-circuits-research.github.io/nlu-demo/model-comparison/) · [Catalog pentru review](experiments/world_context/results/review.csv) · [Definiții](experiments/use_cases/README.md) · [Reproducere](experiments/world_context/README.md)

**wireVSS s-a îmbunătățit pe testul comun. Conversațiile mai libere rămân dificile.** Cei 28.972 de pași de test au fost consultați în mai multe runde. Niciunul nu are peste 100 de fire în lumea inițială. Nu folosim aceste rezultate ca promisiune despre conversațiile oamenilor. Procentul cere ca efectul să fie corect în lumea produsă autonom, inclusiv ce a rămas greșit de la o cerere anterioară.

| Variantă | Desen, 14.959 | Dialog, 14.013 | Toate cele 12 ture corecte, 240 sesiuni |
|---|---:|---:|---:|
| [wireVSS înainte de rundă](experiments/references/results/round/twice-wireVSS-731-test.json) | 12.078 · 80,74% | 7.304 · 52,12% | 0 |
| [wireVSS public acum, steps](experiments/world_context/results/test-steps-wireVSS.json) | 12.615 · 84,33% | 8.575 · 61,19% | 0 |
| [toolVSS public înainte de growth](experiments/references/results/release-toolVSS-test.json) | 10.150 · 67,85% | 7.217 · 51,50% | 0 |
| [toolVSS steps, experiment](experiments/world_context/results/test-steps-toolVSS.json) | 10.352 · 69,20% | 5.935 · 42,35% | 0 |

Până la 90% pentru wireVSS mai lipsesc 849 de cereri corecte de desen și 4.037 de dialog, la aceiași numitori. [Versiunea cb9001d9fe9d6f71](https://github.com/ml-circuits-research/nlu-demo/commit/0d4086de3e8ce9c2c42cb24fc4925a196c9cbdac) încarcă modelul 061e149f3e23 la alegerea wireVSS. Am păstrat celelalte variante în pagina de comparație. [Chromium](experiments/world_context/results/browser-steps.json) a reprodus cele 57 de cereri, 121 de apeluri și 3 tranzacții anulate din eșantionul de dezvoltare. După publicare, toate cele 16 fișiere schimbate față de 1b514d7 au avut aceleași amprente pe Pages și local.

### Ce a învățat și ce lipsește

În [catalogul cu 281 de rânduri](experiments/world_context/results/review.csv), comparați coloanele slots, distinct_text, both și test. Fiecare rând privește o categorie, operație sau valoare. O cerere poate apărea în mai multe rânduri. Rezultatele toolVSS din acest tabel sunt ale experimentului steps. Un procent gol arată că lipsesc cereri de evaluare. [Cele 62 de rânduri suplimentare](experiments/use_cases/results/extended.csv) descriu operațiile de selecție, întrebările și cererile compuse.

* Dintre 89.893 de prezentări în ultima continuare, 63.810 au cel puțin zece ture precedente, 62.931 au peste 100 de fire publice, iar 62.931 (70,01%) îndeplinesc ambele condiții. Acestea au 41.394 de texte normalizate din 23.480 de sesiuni sursă. 58.550 au simultan fapte și noduri, 5.775 cer mai multe efecte, 7.601 raportează un fapt de acum cel puțin două ture. Istoricul suplimentar constă în introduceri sintetice. Modelele nu l-au creat singure la antrenare.
* [Ultima intervenție](https://github.com/ml-circuits-research/sop-llm-dataset/tree/e8b045fd/dataset/assistant/editor-multipart-steps-v1) înlocuiește 1.068 de exemple scurte cu toate replicile de pregătire din 436 de sesiuni. Are 281 de formulări exacte. Doar trei operații apar între țintele adăugate. Cele două variante pornesc separat din aceeași trecere 4, cu aceeași stare AdamW, ordine și 352 de actualizări. Am schimbat și proporțiile operațiilor. Nu atribuim tot câștigul lungimii contextului.
* Pe dezvoltare [wireVSS](experiments/world_context/results/paired-steps-wireVSS-dev.json) trece de la 16.589 la 16.953 din 20.604. Corectează 1.057 și strică 693. [toolVSS](experiments/world_context/results/paired-steps-toolVSS-dev.json) scade de la 14.886 la 14.706. Am ales varianta publicată pe dezvoltare. Nu am schimbat toolVSS public.
* Pe [testul pereche](experiments/world_context/results/paired-steps-wireVSS-test.json), peste varianta intermediară retained, wireVSS câștigă 244 de editări și 789 de cereri de dialog. Intervalele de 95% sunt +0,82 până la +2,45 și +4,41 până la +6,87 puncte. În cele 1.392 de suplimente pierde 30, de la 1.327 la 1.297. La [toolVSS](experiments/world_context/results/paired-steps-toolVSS-test.json) scăderile sunt 307, 341 și 76. Intervalele acoperă sesiunile la o singură inițializare.
* [Pe categorii](experiments/world_context/results/cases-steps-test.csv), la relații între persoane, wireVSS trece de la 3.538 la 4.083 din 6.517. La corecturi scade de la 129 la 116 din 270. La pronume trece de la 469 la 467 din 1.470. La clarificări ajunge la 7 din 120. Niciuna dintre cele 373 de prezentări de clarificări și niciuna dintre cele 221 de corecturi cu pronume nu are peste 100 de fire.

### Unde cade conversația

[În 54 de sesiuni rezervate](experiments/world_context/results/multipart-test.csv), wireVSS steps păstrează toate efectele de pregătire în 21, față de 6 la retained. Are 6 sesiuni complete față de 3. Ultima cerere e corectă în 6 față de 7 cu starea proprie, în 12 față de 18 cu istoria corectă. Cele 12 întrebări duble de test rămân toate ratate. La antrenare au existat 1.460 de prezentări cu două raportări, dar numai 56 de texte. În [exemplele de dezvoltare](experiments/world_context/results/double-questions.csv), la cererea de a spune ambele nume, wireVSS poate citi de două ori numele utilizatorului.

La 515 cereri din 152 de conversații simulate cu Sol, [wireVSS](experiments/world_context/results/transfer-steps-wireVSS.json) trece de la 55 la 53 reușite autonome și de la 121 la 140 cu starea corectă. [toolVSS](experiments/world_context/results/transfer-steps-toolVSS.json) trece de la 35 la 46 și de la 111 la 154. Niciuna dintre cererile suplimentare de antrenare din modulul compus nu coincide textual, după normalizare, cu aceste 515. Scorul strict poate penaliza erori mai vechi. Rezultatele nu dovedesc că wireVSS conversează mai bine în situații libere.

[Probele controlate de dezvoltare](experiments/world_context/results/probes.csv) dau o lume lungă corectă înaintea cererii. La editare wireVSS steps reușește 235/240, iar toolVSS steps 221/240. La reamintirea unui fapt după întrerupere rezultatele sunt 219/240 și 141/240.

[După 34–48 de introduceri, pornind de la zero](experiments/world_context/results/long-development.csv), rezultatul e mult mai slab. Cele 53 de sesiuni sintetice din dezvoltare au 2.314 cereri înaintea ultimelor întrebări. Am verificat în executor răspunsul și efectul de referință la fiecare tură. Pentru 47 de sesiuni am putut păstra lungimea aleasă inițial. Pentru cele șase cu altă formulare a salutului am încercat alte lungimi în același interval. Am păstrat toate sesiunile, fără schimbarea etichetei. [Rezultate pe fiecare sesiune](experiments/world_context/results/long-requests.csv).

| Variantă | Peste 100 de fire și cel puțin 10 ture înainte de final | Greșeală la prima replică | Ultimul răspuns complet, text exact | Ultimul răspuns și starea corecte | Cu starea anterioară corectă |
|---|---:|---:|---:|---:|---:|
| wireVSS anterior | 14/53 | 40/53 | 0/53 | 0/53 | 0/53 |
| wireVSS steps | 53/53 | 20/53 | 8/53 | 0/53 | 17/53 |
| toolVSS public | 0/53 | 44/53 | 0/53 | 0/53 | 0/53 |
| toolVSS steps | 53/53 | 30/53 | 0/53 | 0/53 | 9/53 |

**Interpretare.** Numărul firelor arată cât de mult s-a scris în lume. O valoare atribuită persoanei greșite poate crește dimensiunea și rămâne greșită până la final. Pentru wireVSS steps, executorul a respins doar 20 dintre cele 2.314 cereri pregătitoare. Starea cumulată a fost corectă după doar 103. Această măsură nu spune că fiecare dintre celelalte replici a fost eronată în sine. Scorul scade și dacă o singură eroare veche persistă. Următoarea verificare utilă este cât de des e corectă scrierea locală, ce a fost confundat și cât se păstrează din faptele corecte după fiecare intervenție. La antrenare trebuie exersate și introducerile succesive care au construit lumea, cu referințele lor, corecturi și reluări. Nu formați un nou set din erorile de evaluare.

## Prima comparație cu contexte lungi · 18 decembrie 2026

**Încă nu atingem 90% pe niciunul dintre cele patru rezultate principale.** Scorul strict cere efectul întregii cereri cu lumea pe care a produs-o fiecare model. O eroare dintr-o tură poate afecta răspunsurile următoare. Testul comun a mai fost consultat. Nu îl interpretăm ca estimare pentru chat liber.

| Model și variantă | Desen din 14.959 | Dialog din 14.013 | Sesiuni mixte complete din 240 |
|---|---:|---:|---:|
| [wireVSS anterior, două traversări](experiments/references/results/round/twice-wireVSS-731-test.json) | 12.078 · 80,74% | 7.304 · 52,12% | 0 |
| [wireVSS cu contexte lungi și cereri compuse, retained](experiments/world_context/results/test-wireVSS.json) | 12.371 · 82,70% | 7.786 · 55,56% | 0 |
| [toolVSS public, o traversare](experiments/references/results/release-toolVSS-test.json) | 10.150 · 67,85% | 7.217 · 51,50% | 0 |
| [toolVSS de pornire pentru experiment, două traversări](experiments/references/results/round/twice-toolVSS-731-test.json) | 10.152 · 67,87% | 5.402 · 38,55% | 0 |
| [toolVSS retained, experimental](experiments/world_context/results/test-toolVSS.json) | 10.659 · 71,25% | 6.276 · 44,79% | 0 |

Pe test, [wireVSS](experiments/world_context/results/paired-wireVSS-test.json) a corectat 919 și a stricat 626 de cereri de desen. La dialog a corectat 1.491 și a stricat 1.009. Diferențele sunt +1,96 și +3,44 puncte, cu intervale de 95% de la +1,07 la +2,86 și de la +2,22 la +4,68. Reeșantionăm sesiuni pereche, la o singură inițializare. Mai lipsesc 1.093 de reușite la desen și 4.826 la dialog. Cele 1.392 de cereri suplimentare sunt separate. Rezultatele sunt 1.327 pentru wireVSS și 927 pentru toolVSS retained.

Am evaluat ambele modele la sfârșitul aceleiași intervenții. **Selecția se face pe întreaga dezvoltare.** wireVSS retained a obținut 16.589/20.604 față de 16.576 pentru părintele său. A câștigat 26 de cereri la desen și 33 la dialog și a pierdut 46 în supliment. Nicio sursă întreagă cu reușite nu a ajuns la zero. Plusul total de 0,06 puncte rămâne incert. toolVSS retained a rămas la 14.886 față de 14.897 pentru părintele său. Rezultatul final al acestui experiment este raportat separat de alegerea pentru demo. Rămâne disponibil în comparație. [Curbe și amprente](experiments/world_context/results/inputs.json) și [rezultate pe dezvoltare](experiments/world_context/results/development.csv).

### De unde începe review-ul

1. [Catalogul celor 95 de operații](experiments/world_context/results/exposure.csv) arată exemplele din fiecare împărțire și expunerea reală în retained. Ambele modele au 66 de operații. 64 au apărut în antrenarea acestei runde, 58 cu context lung. Lipsesc frame-inverse și frame-related. Cele 379 de prezentări cu dialog-pick și cele 899 cu knowledge-find au doar context scurt. [Cele 29 de operații noi](experiments/use_cases/results/operations.csv) sunt în meniu la apiLLM. Au date separate verificate. Nu au fost antrenate în modelele mici.
2. [Catalogul cazurilor cu definiții](experiments/use_cases/README.md), [dezvoltare](experiments/world_context/results/cases-dev.csv), [test comun și supliment](experiments/world_context/results/cases-test.csv). Un rând poate indica un tip de cerere, o operație sau o valoare din catalog. Rândurile se suprapun. Aceste rezultate privesc cererea întreagă. De exemplu, la wireVSS, crearea săgeților trece de la 891 la 1.002 din 1.386, corecturile scad de la 145 la 129 din 270, alegerea după clarificare trece de la 0 la 6 din 120. Verificați ce candidați existau înaintea întrebării.
3. [Comenzi și metodologia completă](experiments/world_context/README.md). Pentru fiecare situație nouă precizăm și ce informații trebuie să rămână neschimbate. Numărăm separat formulările, sesiunile, contextele și repetările la antrenare. Păstrăm inclusiv eșecurile de citire și de execuție.

### Ce schimbă efectiv datele

[Rețetele de context](https://github.com/ml-circuits-research/sop-llm-dataset/tree/e8b045fd/dataset/assistant/editor-context-v1) acoperă 864.502 cereri comune de antrenare. La 590.206 (68,27%) putem adăuga în siguranță peste 100 de fire de stare după cel puțin 10 cereri anterioare. Numărătoarea exclude sintaxa curentă, catalogul și apelurile. Istoricul provine din 2.048 de combinații sintetice de 34–48 de introduceri de fapte, executate succesiv în JavaScript. Aceste combinații testează rezistența la informații nerelevante. Ele nu reprezintă sute de mii de conversații umane. Reproducerea pe prima partiție a dat aceleași înregistrări la toate cele 50.771 de sesiuni. Reîmpachetarea tuturor celor zece partiții a confirmat toate amprentele repartizărilor și tablourilor de antrenare.

Am continuat separat cele două modele de la trecerea 4, cu AdamW păstrat, **89.893 de prezentări și 352 de actualizări pe variantă**. În retained sunt 62.931 (70,01%) cu context lung. 4.990 de prezentări provin din [436 de cereri compuse cu 337 de texte distincte](https://github.com/ml-circuits-research/sop-llm-dataset/tree/e8b045fd/dataset/assistant/editor-compound-context-v1). Am restabilit în retained 3.931 de exemple din modulele de identitate și cunoaștere. Comparația față de părinte schimbă mai multe lucruri simultan.

**Unde putem izola efectul contextului.** Pe [probele pereche](experiments/world_context/results/probes.csv), la aceleași cereri și aceleași greutăți inițiale, comparația original → history schimbă numai contextul de antrenare. În 240 de editări după multe fapte, wireVSS trece de la 125 la 239, toolVSS de la 0 la 225. La 240 de întrebări despre un fapt anterior, wireVSS trece de la 223 la 225, toolVSS de la 0 la 145. Fiecare cerere pornește cu starea corectă. Aceste probe sunt construite pe dezvoltare. Pe întreaga dezvoltare, simpla adăugare a contextului a scăzut ambele scoruri.

**Cererile compuse.** În [54 de sesiuni de test separate](experiments/world_context/results/multipart-test.csv), wireVSS retained rezolvă 18 cu starea anterioară dată corect, 7 dacă trebuie s-o construiască singur și 3 cu toate replicile corecte. toolVSS retained obține 10, 2 și 0. Pe [dezvoltare](experiments/world_context/results/multipart.csv), verificarea tuturor răspunsurilor afișate împreună cu efectul reduce wireVSS retained de la 27 la 22 din 53. [Cele 12 întrebări duble](experiments/world_context/results/double-questions.csv) arată distinct repetiția unei valori și simpla inversare a ordinii. Păstrăm scorul strict neschimbat.

**Conversații separate.** Pe 515 cereri din 152 de conversații simulate cu Sol, varianta original antrenată același număr de pași → retained scade la [wireVSS](experiments/world_context/results/transfer-wireVSS.json) de la 63 la 55 și la [toolVSS](experiments/world_context/results/transfer-toolVSS.json) de la 43 la 35 cu starea proprie. Cu starea corectă, 153 → 121 și 144 → 111. Nu există dovezi aici că dialogul liber s-a îmbunătățit.

**Date suplimentare.** [Șapte continuări](experiments/world_context/results/continuations.json) cu AGY, Devin și Terra, profesor Terra, publicate în [repo-ul de date](https://github.com/ml-circuits-research/sop-llm-dataset/tree/b9a533ca/dataset/assistant). Din 342 de cereri, 257 au fost executate, 83 anulate de executor și 2 au avut erori de citire. Toate cele 257 au cel puțin zece ture precedente, 236 au fapte și noduri, iar 182 au și peste 100 de fire de stare. 67 rămân izolate în sesiuni cu concepte rezervate, alte 91 depășesc fereastra actuală. Cele 99 de candidate rămase, dintre care 38 lungi, nu au intrat în această antrenare. Estimarea cumulată PWorker pentru apelurile plătite din 18 decembrie este de 99,373 USD. Generarea plătită este oprită.

## Istoricul deciziilor și al măsurătorilor

**Ipoteză de verificat.** Schimbarea adreselor fără schimbarea problemei afectează ambele modele. toolVSS rezumă firele printr-o sumă și poate pierde informația despre cine indică pe cine. Încă nu știm cât explică asta din diferența față de wireVSS. Controlăm separat numerotarea, propagarea conținutului și folosirea rezultatelor intermediare.

## Catalogul pentru review · ce învață modelele și ce măsurăm

Deschideți [tabelul de acoperire](experiments/use_cases/results/matrix.csv), [definițiile](experiments/use_cases/cases.csv), [măsurile și exemplele pe împărțiri](experiments/use_cases/results/coverage.csv) și [metoda de reproducere](experiments/use_cases/README.md). Pentru fiecare situație nouă declarăm ce ar trebui să schimbe în lume, ce trebuie să rămână neschimbat și ce răspuns trebuie livrat. Numărăm și cazurile absente. Rezultatul măsoară ce programe au etichetele, fără predicții de model.

| Situație observabilă | Antrenare | Texte distincte la antrenare | Dezvoltare | Test comun | Test suplimentar | Simulări separate |
|---|---:|---:|---:|---:|---:|---:|
| Cereri | 871.051 | 461.752 | 20.604 | 28.972 | 1.392 | 4.554 |
| Pronume urmat de raportarea unui fapt | 28.437 | 28 | 560 | 1.230 | 0 | 26 |
| Mai multe scrieri de fapte | 13.813 | 7.599 | 285 | 240 | 60 | 10 |
| Două raportări | 0 | 0 | 0 | 0 | 0 | 1 |
| Scriere și replică din catalog | 0 | 0 | 0 | 0 | 0 | 5 |
| Desen și alt domeniu în aceeași cerere | 0 | 0 | 0 | 0 | 0 | 101 |
| Crearea mai multor noduri | 0 | 0 | 0 | 0 | 0 | 217 |
| Reluarea unei săgeți după intervenție | 1.143 | 1.052 | 0 | 0 | 0 | 0 |
| Cel puțin zece ture anterioare și peste 100 de fire de stare | 0 | 0 | 0 | 0 | 0 | 0 |

Cele 560 de cereri de dezvoltare cu rezolvare de pronume și raportare au toate formulări întâlnite la antrenare. Pe testul comun sunt 100/1.230. Lumile sunt diferite. Cele patru loturi libere, open-first până la open-fourth, sunt coloana separată de simulări. Un program executabil poate fi incomplet sau greșit semantic. Verificarea manuală trebuie să distingă aceste situații, inclusiv la rândurile cu succes la executor. Exemplele proprietarului rămân exclusiv pentru test individual.

Din cele 4.554 de cereri executabile în simulări, 1.023 vin după cel puțin zece ture, însă niciuna nu are peste 100 de fire de stare. Am găsit 267 cu două propoziții interogative conform cititorului, însă niciuna cu două raportări. Acest semnal cere control semantic. Unele întrebări primesc alt tip de răspuns. [Pilotul separat pe selecții](experiments/bulk/training/README.md) are 480 de ținte de antrenare, 59 de dezvoltare și 60 de test. [Datele](https://github.com/ml-circuits-research/sop-llm-dataset/tree/89adfabb/dataset/assistant/editor-bulk-v1) păstrează în diagnostic cazul cu al șaselea nod «and».


## Următoarea versiune · selecții și reluări înainte de multiplicarea datelor

Decizia proprietarului din 18 decembrie permite publicarea după verificări. „Meniu” înseamnă lista de apeluri, tipurile și ordinea argumentelor, țintele admise și rezultatele declarate. Cele 66 de operații rămân reproductibile pentru modelele existente. Noul profil se construiește separat. În demo se oferă numai profilul pe care fiecare model îl poate executa. Pentru cele mici facem exemple și antrenare după probele de executor și comparația cu Terra.

**Contracte propuse înainte de implementare**

* Desen. Refolosim draw.selection cu membri unici în ordinea cerută. Selectăm după categorie, proprietate, incidență, vecini, grup, enumerare din sintaxă sau diferență cu un membru. Păstrăm draw-find pentru inspecție. Setarea, ștergerea, deplasarea, deplasarea relativă, scalarea și copierea acceptă și mulțimi. Pentru săgeți, un singur capăt poate fi o selecție. Un lanț are nevoie de ordine explicită. Crearea în serie consumă o enumerare de valori verificate, inclusiv pentru bare. Deplasarea sau redimensionarea pe ambele axe are două componente, fără selecție forțată.
* O operație pe o mulțime este atomică. O revizie, o singură anulare, raport cu identități, schimbări și omisiuni. Refuzăm selecții goale și ținte invalide. Sărim efectele deja prezente, inclusiv muchiile în aceeași direcție. Nu suprascriem etichete. Ștergerea colectivă cere acord pe obiectele concrete. Prototipul anterior de conectare din experiments/selection_links este doar un reper pentru durata programelor și costul în fire.
* Întrebări. Un modul comun de sesiune deține întrebările cu ID, autor, tură, motiv, operație suspendată, argumente stabile și tură sursă, rol rămas, candidați și stare (deschisă, rezolvată, anulată, depășită). Păstrăm și întrebările omului, subiectele recente și ultima selecție. w.dialogue descrie întrebări, dar nu conține contractul tranzacției suspendate. w.request ține de vechiul motor. Folosim schema editorului, fără alt cititor.
* Deschiderea, reluarea și anularea sunt operații explicite. Reluarea unei întrebări reconstruiește argumentele permise de contract și verifică din nou dovezile. Niciun pointer la o valoare efemeră dintr-o tură încheiată. La ambiguitate cerem clarificare. Un răspuns scurt poate închide numai întrebarea identificată. O editare fără legătură nu o închide. Ștergerea sau redenumirea unui candidat o marchează depășită. Confirmarea acțiunilor distructive rămâne sub controlul omului.
* Tipurile și importurile noi se declară în modules.sop și families.json ale profilului, cu verificare de proprietar, sensul legăturilor, efecte permise, tranzacție, salvare și recitire. Contractele de tool conțin numai apeluri. Modelul decide ce cere omul. Executorul verifică efectul.

**Măsurare.** Aceleași intenții și lumi la cele două meniuri. Verificăm cel mai scurt program demonstrabil, ce încape în 12 apeluri și ce încape în 256 de poziții. Conectare în masă, recolorare condiționată, ștergere selectivă, cinci noduri și lanț ordonat. Întreruperi de la zero la trei ture, două întrebări simultane, răspuns la cea mai veche, candidat șters. Verificăm efectul, răspunsul, salvarea, undo și refuzurile. La Terra prin PWorker raportăm separat câte rezolvă, pașii și refuzurile. Fără date de test personale în prompturi.

**După contracte.** Diversificăm cea mai mare parte a corpusului fără apeluri plătite, prin lumi anterioare compuse din comenzi independente deja verificate. Înregistrăm proveniența, excludem orice contaminare între împărțiri și reluăm programele pentru a detecta interferențe. Numărăm separat contexte relevante, distractori coerenți și istorii naturale. Nu marcăm drept reușită un răspuns care lasă o întrebare neacoperită.

## Ce contează la următoarea antrenare · decizia proprietarului, 17:00 CET

**Măsura principală pentru date este numărul de cereri de învățat care vin după minimum zece schimburi confirmate și au peste 100 de fire publice de stare înaintea lor.** Numărăm intersecția, procentul și sesiunile distincte, separat pentru dialog, desen și folosirea ambelor. Măsurăm la începutul cererii, fără catalog, text, sintaxă, valori ale cererii, rezultate viitoare sau istoric privat. Păstrăm rolurile deja înregistrate. O eroare anulată de executor nu avansează ceasul. Nu umplem artificial contextul. Numărul de exemple în această categorie măsoară acoperirea, nu succesul modelului.

În [antrenarea publicată](experiments/augmentation/results/context-depth.json) sunt **0/871.051** exemple care întrunesc ambele condiții. În primul adaos deschis sunt **0/937**. Baza are 13.813 cereri cu mai multe scrieri frame-set. Are zero cu două dialog-report, zero cu frame-set împreună cu dialog-report și zero cu frame-set împreună cu dialog-reply. Aceasta măsoară acoperirea unor forme de program. Nu stabilește singură dacă fiecare clauză din text a fost rezolvată.

Continuăm sesiuni din edițiile de antrenare deja publicate. Refacem din comenzile lor lumea și legăturile prin executor, păstrând originea și separând prefixul de noile ținte. Persoana simulată vede conversația și desenul, profesorul doar starea publică și cererea. Alternăm activități reale, persoane, corecții, întrebări despre ceva discutat mai devreme și intervenții pe diagramă. Verificăm distinct afirmațiile păstrate, fiecare răspuns livrat și fiecare editare. Omiterea unei cerințe de către model și suprascrierea de către executor a unui răspuns corect sunt defecte diferite. Exemplele proprietarului rămân exclusiv probe private.

## Câtă memorie vede wireVSS la antrenare · 16:55 CET

[Numărătoarea](experiments/augmentation/results/context-depth.json) citește chiar intrarea înainte de prima alegere. [Metoda și comanda](experiments/augmentation/README.md#how-much-state-reaches-training) verifică amprenta datelor și ordinea loturilor din cele patru treceri care au produs `03acabca9d66`.

| Înaintea cererii | Baza, 871.051 cereri | Cu repetări, 3.616.140 prezentări | Adaosul deschis, 937 cereri |
|---|---:|---:|---:|
| Cel puțin un schimb anterior | 370.981 | 1.577.040 | 856 |
| Cel puțin zece schimburi | 18.267 | 89.448 | 167 |
| Cel puțin un fapt de dialog activ | 275.568 | 1.195.388 | 78 |
| Fapte și noduri simultan | 265.771 | 1.063.084 | 12 |
| O întrebare sau o clarificare deschisă | 9.224 | 53.272 | 0 |
| Programul raportează un fapt dintr-un schimb anterior | 92.254 | 395.396 | 6 |
| Același caz cu cel puțin un schimb intercalat | 74.532 | 321.241 | 5 |

Baza conține 1.384.311 fire de apel și 871.051 decizii de oprire. Cele 11.885.682 apariții ale firelor de stare includ fapte repetate pe durata sesiunii. Mediana este 12, maximul 32, cel mult patru fapte active. La prima decizie, cu cererea și observațiile incluse, mediana este 35 și maximul 159. Limita de 256 se aplică întregii secvențe cu rezultate intermediare. Controlul folosește starea construită de programele de referință, iar la rulare modelul poartă efectele propriilor alegeri. Analiza separă prezența unui fapt de folosirea lui printr-un rezultat cu sursa într-o tură anterioară. Aceasta este o limită inferioară pentru folosirea memoriei.

Cererile mai lungi și mai multe schimburi nu rezolvă singure lipsa faptelor. Am pornit și un lot de 32 de sesiuni cu până la 24 de schimburi, în care persoana simulată îmbină o poveste personală cu un desen. Păstrăm rezultatele pozitive și negative. Pentru comparații viitoare, 10.000–20.000 de cereri noi care exersează memoria ar acoperi circa 6,7–13,4% dintr-o trecere cu ponderea actuală. Acesta este un ordin de mărime pentru proiectarea experimentului. Măsurăm câștigul la volume intermediare și costul pentru o referire efectivă. Nu există încă un volum demonstrat suficient.

### Formatul intrării în demo

[Setările publicate](https://ml-circuits-research.github.io/nlu-demo/settings.html) la [5a9ee32](https://github.com/ml-circuits-research/nlu-demo/commit/5a9ee32) cer întâi motorul. apiLLM permite NL Direct sau firele rVSS ori brainVSS. La NL Direct cititorul furnizează în continuare valorile copiabile și dovezile. La intrarea sintactică, textul din câmpul cererii este înlocuit de fire. Modelele locale rămân pe fire. Testul Chromium a verificat 27 de cereri interceptate local cu transport simulat, iar verificarea după publicare a confirmat toate cele 15 fișiere. Nicio greutate nu s-a schimbat.

## Varietatea programelor și ce vede modelul · 16:38 CET

**Separarea datelor.** Cererile și lumea proprietarului au fost folosite doar ca test privat, cu deciziile înregistrate. Excludem aceste conversații din corpus, din cererile către furnizori, din selecție și din exemplele date simulatoarelor. Putem măsura lipsurile generale pe programele de antrenare și putem varia independent situațiile din simulări.

[Numărătoarea programelor](experiments/augmentation/results/open-first-mix.json) folosește aceleași unități pentru ambele ediții. O secvență reține operațiile în ordine, fără argumente. Lungimea unei sesiuni numără numai cererile care oferă ținte. [Reproducere](experiments/augmentation/README.md#open-session-coverage-before-training).

| Ce apare în date | Antrenarea inițială | Terra, primele două loturi deschise și fluxul SODA |
|---|---:|---:|
| Cereri cu țintă | 871.051 | 937 |
| Sesiuni cu cel puțin o țintă | 510.081 | 81 |
| Sesiuni cu o singură țintă | 421.063 | 1 |
| Sesiuni cu cel puțin zece ținte | 9.405 | 66 |
| Secvențe distincte pe cerere | 83 | 230 |
| Perechi distincte de secvențe consecutive | 265 | 583 |
| Cel puțin două creări de noduri într-o cerere | 0 | 41 |
| Cel puțin două săgeți într-o cerere | 2.633 | 28 |
| Citire de câmp prin frame-lookup | 102.327 | 50 |
| Căutare în bibliotecă | 1.948 | 1 |

În [edițiile noi](https://github.com/ml-circuits-research/sop-llm-dataset/tree/540ad3b1/dataset/assistant), 359 din 937 de cereri folosesc una dintre cele 193 de secvențe absente în baza veche. Pot exista și pași inutili. Aceste programe au trecut reluarea tehnică, fără verdict semantic. Nu au participat la comparația pe cele 774 de cereri revizuite. În acea comparație, la prima trecere suplimentară, wireVSS a trecut 16.154/20.604 cereri de dezvoltare fără simulări și 16.049 cu simulări. Ambele brațe păstrează modelul inițial de la trecerea 4, cu 16.576/20.604.

### Următoarea comparație înregistrată înainte de măsurare

Ediția `open-first` testează dacă diversitatea din cele 937 de cereri ajută modelele să folosească lumea curentă. Am ales această intervenție pentru cele 193 de forme noi. Numărul mic de căutări din bibliotecă nu permite concluzii despre cunoștințe. Repetăm [aceeași comparație pereche](experiments/augmentation/README.md) din aceleași două puncte de pornire cu optimizatorul păstrat. Rezervăm aceleași poziții în fiecare pereche, cu expunerea medie a suplimentelor originale. Selecția se face prin efect autonom pe toate cele 20.604 cereri de dezvoltare. Păstrăm rezultatele separate pe desen și dialog, inclusiv la prima trecere suplimentară. Nu există date de la proprietar în acest lot. Ediția de transfer și sesiunile de test rămân în afara antrenării. Celelalte loturi deschise nu trebuie adăugate retroactiv în această comparație.

### Intrarea apiLLM

[Contractele și formarea mesajului](experiments/api/single.mjs) specifică o operație cu tipurile argumentelor pe fiecare linie. [Starea publică](browser/editor-vm.mjs) conține fire SOP pentru obiecte, proprietăți, selecție, rezumatul istoricului de editare, clarificări și memoria activă. [Intrarea textuală](browser/editor.mjs) include mesajul curent și identificatorii valorilor copiabile din citire. [Adaptorul de scheme](experiments/schema_tools/frames.mjs) include și declarațiile și marcajele. La următoarea decizie se adaugă firele operațiilor executate în această cerere, rezultatele și eventual motivul ultimului refuz. Conversația integrală și arborele sintactic complet nu sunt în acest mesaj. În simulatorul deschis, partea publică fixă se mută în instrucțiunile de sistem pentru reutilizare. Profesorul poate anunța și oprirea după un apel reușit. Omul simulat primește schimburile anterioare și desenul vizibil.

**Verificări separate.** [Proba pe 14 cereri sintetice](experiments/api-diagnostic/sample-board.md) are 12 reușite stricte pentru Terra și câte 7 pentru fiecare politică locală. Un program alternativ al ambelor modele locale obține același desen și aceeași selecție. Acest lot este prea mic pentru o estimare generală. În testul privat am reluat 26 de cereri cu 85 de decizii înregistrate și 24 de gesturi directe. Am verificat efectele și restaurarea lumii. Reluarea deterministă nu măsoară capacitatea modelului de a alege din nou aceiași pași.

**Limită de instrument.** În [schema de acces](worlds/knowledge/access.sop) sunt nouă câmpuri pentru animale, geografie și zile. [Adaptorul](browser/library-acts.mjs) numără rândurile SQLite și publică numai faptele acoperite de aceste declarații. O căutare cu rezultate poate deci oferi zero dovezi modelului. O căutare fără dovezi poate și bloca revenirea la clarificare. Separat, o replică din catalog în formă de întrebare nu creează automat o întrebare activă în memorie. Acestea sunt limite de testat pe intrări independente înaintea schimbării meniului.

## Ce acoperă demo-ul și testul · 16:30 CET

[Demo-ul publicat](https://ml-circuits-research.github.io/nlu-demo/) la [ad9a459](https://github.com/ml-circuits-research/nlu-demo/commit/ad9a459) păstrează ponderile. Am verificat cele 12 fișiere livrate. Cele patru butoane de fișiere au pictograme, titluri și nume accesibile. [Settings](https://ml-circuits-research.github.io/nlu-demo/settings.html) arată dacă e activ API-ul și permite pornirea explicită cu modelul ales. În chat vezi cine răspunde. O propunere de ștergere a unui obiect de către model cere confirmare, inclusiv pentru săgețile care ar dispărea. La refuz se păstrează lumea inițială. Editarea directă rămâne la fel.

| Ce am verificat | Stadiu măsurabil | Ce am aflat |
|---|---:|---|
| Adrese, legături, apoi două traversări | 8/8 antrenări și evaluări, 100% | În demo rulează wireVSS cu două traversări și toolVSS cu una |
| Comparație comună API și local | 8/8 modele pe 106 cereri, 100% | [Opus 102, Terra 98](comparation.md). Comparația completă pe 149 are modele lipsă |
| Verificare separată cu Terra | 14/14 probe executate, 100% | [12/14 reușite](experiments/api-diagnostic/sample-board.md) cu starea inițială verificată la fiecare probă |
| Sesiuni mixte de 12 cereri | 240/240 evaluate, 100% | wireVSS a rezolvat integral 0/240 |
| [Simulări revizuite](experiments/augmentation/results/reviewed-steps.json) | 774 cereri pregătite | Comparăm ambele modele cu și fără aceste cereri, la același buget. Selecția e pe dezvoltare |
| [Evaluare separată cu Sol](https://github.com/ml-circuits-research/sop-llm-dataset/tree/d751f90f/dataset/assistant/simulated-reviews-v1/simulated-conversation-human-sol-new-dialogue-transfer-v1) | 643/643 ture confirmate revizuite, 100% | 520 acceptate înainte de verificarea finală, 122 păstrate pentru context, una respinsă. Din 176 sesiuni au intrat aici cele 152 cu scop atins |
| [Conversații libere Terra](https://github.com/ml-circuits-research/sop-llm-dataset/tree/d751f90f/dataset/assistant/simulated-conversation-human-open-0-v1) | Primul lot publicat, 24/24 sesiuni | 367/448 tranzacții confirmate. Procentul de 81,9% privește executarea, calitatea semantică rămâne necunoscută |
| [Observații despre roluri](experiments/role-observations/role-job.md) | 2/2 verificări CPU, 0/2 antrenări | Se păstrează comparația separată de schimbarea datelor |
| Alegerea argumentelor pe rând, recurență, panou orb final | 0% pe aceste probe | În așteptare. toolLLM rămâne în pauză |

### De ce cifrele de test nu descriu o sesiune liberă

[Auditul](experiments/references/results/request-coverage.json) folosește amprentele matricelor antrenate și ale predicțiilor publicate. Textul este comparat după normalizarea majusculelor și a spațiilor. Starea poate fi diferită chiar când textul este același.

| Model public | Desen, 14.959 | Desen cu text nou, 12.643 | Dialog, 14.013 | Dialog cu text nou, 10.977 |
|---|---:|---:|---:|---:|
| wireVSS | 80,74% | 86,24% | 52,12% | 45,93% |
| toolVSS | 69,86% | 76,10% | 47,12% | 43,13% |

În 871.051 de cereri de antrenare sunt 83 de secvențe distincte de operații dacă ignorăm argumentele. Toate cele 77 din test sunt între ele. 5.352/28.972 texte din test se repetă la antrenare. Cele două domenii se comportă diferit pe formulări noi. Repetarea textului explică doar o parte posibilă din diferență. Consultarea repetată a testului creează risc de optimizare indirectă. Cifrele de aici sunt diagnostic retrospectiv.

Atât în antrenare, cât și în test sunt zero programe cu două creări de nod prin draw-node sau draw-shape în aceeași cerere, zero replici de catalog combinate cu alt apel și zero scrieri de fapt urmate de raportare în aceeași cerere. În antrenare există totuși 443 de cereri scurte de identificare proprie, normalizate fără punctuație finală, cu citirea și raportarea unui fapt. Lipsa exemplelor nu poate explica toate confuziile dintre vorbitori.

[Controlul de redenumire](experiments/references/results/rename-context.json) păstrează aceeași selecție și schimbă doar formularea pentru fiecare dintre 81 de perechi de etichete. wireVSS trece 81 cu subiect explicit, 80 cu pronume și 68 cu subiect omis. toolVSS trece 78, 79 și 65. Niciuna dintre aceste probe nu a provocat ștergerea văzută de proprietar. Am reprodus separat toate cele 14 replici din prima sesiune a proprietarului în Chromium înaintea schimbării interfeței. Ulterior am verificat anularea ștergerii. Conversațiile proprietarului rămân private, în afara antrenării și a selecției.

În a doua sesiune, exportul indică wireVSS pentru fiecare decizie din text și un gest direct. rVSS citește cererea. Numele rostit de bot vine din catalogul de replici. Pe proba separată Terra, toolul de formă a refuzat pluralul deși cititorul avea cuvântul, iar două apeluri cu singularul au trecut. La o cerere pentru două noduri generice, Terra a cerut nume, deși executorul putea crea ambele obiecte. Proba mică nu estimează fluența.

Pentru reproducere, din mediul comparației cu `R` exportat și ambele arhive în demo, rulați `python -B experiments/references/request_coverage.py` și `node experiments/references/rename-context.mjs`. Pentru interfață folosiți `node experiments/api-ui/refresh-chat.mjs ../nlu-demo/docs` și `node experiments/api-ui/check-browser.mjs ../nlu-demo/docs`. Testul în Chromium folosește furnizori simulați, iar proba Terra folosește pworker.

## Câte exemple folosim · 15:57 CET

[Numărătoarea](experiments/augmentation/results/reviewed-steps-volume.json) folosește intrările reale pentru meniul cu 66 de operații. O cerere este un mesaj împreună cu lumea de la acel moment. Numărul formulărilor distincte ignoră diferențele de majuscule și spații. Același text poate cere alte acțiuni în altă stare.

| Date disponibile | Cereri | Formulări distincte | Apeluri cu argumente | Încheieri de cerere | Total decizii |
|---|---:|---:|---:|---:|---:|
| Baza inițială | 871.051 | 461.752 | 1.384.311 | 871.051 | 2.255.362 |
| Simulări revizuite | 774 | 758 | 1.403 | 744 | 2.147 |
| Împreună | 871.825 | 462.474 | 1.385.714 | 871.795 | 2.257.509 |

[Sursele](https://github.com/ml-circuits-research/sop-llm-dataset/tree/01f13515/dataset/assistant) sunt păstrate separat. [Selecția](experiments/augmentation/results/reviewed-steps.json) are 166 de sesiuni utile din 168 reluate, cu 722 de formulări care lipsesc din baza inițială. Au rămas 732 de cereri aprobate integral și 42 cu decizii aprobate individual. În 30 dintre cele 42 am omis încheierea. Simulările acoperă 35 de operații din 66 și 52 de secvențe distincte de operații. La trei coduri de relație absente din vocabularul de antrenare inițial, encoderul folosește contribuția neutră, identic în ambele modele.

În varianta cu simulări, o trecere cuprinde 899.363 de prezentări din bază și 4.672 din simulări (0,52%). Martorul folosește 904.035 din bază. Toate cele patru continuări pornesc din trecerea a patra a arhitecturii corespunzătoare. Comparația pornește de la aceeași variantă cu două traversări în ambele familii. Pentru toolVSS, versiunea publică are în continuare o singură traversare. Job pworker `gpu-28bb6fcdc0bb`, pornit la 15:56. Cifrele din tabel descriu datele disponibile anterior repetărilor. Rezultatele se măsoară separat.

Comenzile de pregătire sunt în [ghid](experiments/augmentation/README.md). În acel mediu, `TRAIN="$R/augmentation/reviewed-steps" python -B experiments/augmentation/volume.py` reface tabelul pe CPU verificând numărul de etichete din fișierul efectiv de antrenare.

## Ce învață fiecare model dintr-o conversație · 15:49 CET

O conversație de zece cereri poate furniza zece stări de pornire și mai multe decizii la fiecare cerere. La fiecare alegere, politica primește firele cererii curente, lumea vizibilă și rezultatele deja publicate. Executorul produce lumea următoare. Politica învață apelul și argumentele. Încheierea unei cereri este o decizie separată. Scopul privat, terminarea întregii conversații și replicile viitoare rămân în afara intrării și a țintelor.

Dacă din „I have an interview on Sunday in Paris” apar doar interviul și ziua, păstrăm cele două decizii corecte. Omiterea orașului face nepotrivită oprirea acolo. La următoarea cerere se vede exact lumea creată, cu orașul încă absent. [Regula de selecție](experiments/simulated_conversation/training.md) permite și excluderea unui apel inutil urmat de două apeluri corecte. Refacem toate efectele acceptate de executor pentru a păstra contextul real.

[Comparația stabilită înaintea antrenării](experiments/augmentation/README.md) pornește fiecare pereche din aceleași greutăți și aceeași stare AdamW. Păstrăm numărul de actualizări și înlocuim o parte din cereri cu exemplele revizuite. Comparăm efectul autonom pe dezvoltare și, separat, pe conversații cu alt utilizator simulat și alte obiective. Publicăm și rezultatul la aceeași trecere, chiar dacă selecția păstrează modelul de pornire. Coerența rămâne o ipoteză de verificat în conversații noi.

[Exercițiul separat despre roluri](experiments/role-observations/role-job.md) a trecut verificarea CPU pe cele două implementări de inferență, cu 42 de decizii identice. Urmează după comparația datelor simulate. [Comparația prin API](comparation.md) include și probele cu Terra, Sol și Opus pe aceleași 24 de cereri.

## Stabilitatea referințelor în wireVSS publicat

Pe dezvoltare, cele cinci poziții goale în [catalog](experiments/references/results/round/twice-wireVSS-731-catalog.json) sau la începutul [sesiunii](experiments/references/results/round/twice-wireVSS-731-session.json) păstrează exact aceleași 16.576 de reușite din 20.604 (80,45%). La [redenumirea declarațiilor](experiments/references/results/round/twice-wireVSS-731-rename.json) rămân 12.919 (62,70%), cu 3.722 pierderi și 65 câștiguri. Modelul încă depinde de numele declarațiilor. Reproducere prin `python -B experiments/references/final.py twice-wireVSS rename catalog session` în mediul rundei de referințe.

## Livrare verificată și colectarea conversațiilor · 15:24 CET

[Versiunea 71705323](https://github.com/ml-circuits-research/nlu-demo/commit/71705323267dc1067b4ad33868eb3fd454445d3d) rulează pe [Pages](https://ml-circuits-research.github.io/nlu-demo/?mode=wireVSS). Am verificat pe server paginile, manifestele și amprentele arhivelor. wireVSS folosește două traversări, toolVSS păstrează o traversare. Varianta toolVSS cu două traversări rămâne în [comparație](https://ml-circuits-research.github.io/nlu-demo/model-comparison/).

[Comparația pe aceleași sesiuni](experiments/references/two-hop-release/versus-installed.json) folosește efectul autonom strict. Intervalele de 95% sunt calculate prin reeșantionarea sesiunilor. Pentru refacere se folosește `python -B experiments/references/two-hop-release/compare_releases.py` pe urmele locale identificate prin amprente. Acest test a mai fost consultat.

| Candidat față de versiunea instalată anterior | Cereri recuperate | Regresii | Diferență în puncte procentuale și interval de 95% |
|---|---:|---:|---:|
| wireVSS desen | 1.579 | 790 | +5,27 [4,27, 6,28] |
| wireVSS dialog | 1.280 | 1.055 | +1,61 [0,37, 2,82] |
| toolVSS desen | 1.837 | 1.835 | +0,01 [−1,19, 1,25] |
| toolVSS dialog | 695 | 2.510 | −12,95 [−14,36, −11,51] |

În [cele 240 de sesiuni mixte](experiments/references/results/round/twice-wireVSS-731-panel.json), noul wireVSS trece primele șase cereri fără greșeală în 73 de sesiuni, primele șapte în 4 și primele opt în 0. Rezultatul măsoară secvența completă până la fiecare punct.

**Cererea proprietarului.** Prin pworker, agy și Devin joacă independent utilizatorul pe obiective sintetice diferite. Pentru fiecare decizie păstrăm firele vizibile înainte și după apel. Verificarea în executor precedă judecata de intenție. Evaluăm separat și turele utile din sesiuni întrerupte. O eroare ulterioară nu invalidează automat o alegere anterioară dovedită. Scopurile private nu intră în decizia modelului sau în revizia semantică.

## Două traversări ale legăturilor SOP · 15:13 CET

**Concluzie.** Noua variantă wireVSS câștigă 789 de cereri de desen și 225 de dialog pe testul comun față de cea instalată la 14:22. La toolVSS diferența dintre dezvoltare și test este prea mare pentru a considera problema rezolvată. Modelele din tabel au văzut aceleași date ca runda anterioară. Niciunul nu a primit încă datele simulate.

| Versiune | Desen test / 14.959 | Dialog test / 14.013 | Dialog fără replicile de catalog / 11.983 | Mixte integral corecte / 240 |
|---|---:|---:|---:|---:|
| [wireVSS, două traversări](experiments/references/results/round/twice-wireVSS-731-test.json) | 12.078 · 80,74% | 7.304 · 52,12% | 6.020 · 50,24% | 0 |
| [toolVSS, două traversări](experiments/references/results/round/twice-toolVSS-731-test.json) | 10.152 · 67,87% | 5.402 · 38,55% | 4.131 · 34,47% | 0 |

Măsurăm efectul strict la sfârșitul cererii cu starea proprie. Pe același test deja consultat, 90% ar cere cel puțin 13.464 reușite la desen și 12.612 la dialog. Lui wireVSS îi lipsesc 1.386 și 5.308. La conceptele rezervate, wireVSS a rezolvat 48/396 pentru `hobby` și 2/204 pentru `group`. Pe [perechile controlate](experiments/references/results/twice-marker-pairs.json), wireVSS a urmat marcajul în ambele sensuri în 84/84 perechi, iar toolVSS în 65/84. Izolarea legăturii verifică posibilitatea de a o urma. În conversații sunt mai multe variante, iar greșelile se propagă.

### Alegere și verificare înainte de livrare

Job pworker `gpu-d247d60da378`. Aceeași inițializare, ordine și regulă de oprire ca runda precedentă. Din 20.604 cereri de dezvoltare cu stare proprie, inclusiv 901 suplimentare, rezultatele pe treceri sunt următoarele.

| Model | T1 | T2 | T3 | T4 aleasă | T5 | Desen la T4 / 11.506 | Dialog la T4 / 8.197 | Supliment / 901 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [wireVSS](experiments/references/results/round/twice-wireVSS-731-selection.json) | 14.489 | 15.656 | 15.806 | 16.576 | 16.488 | 10.580 | 5.171 | 825 |
| [toolVSS](experiments/references/results/round/twice-toolVSS-731-selection.json) | 10.200 | 13.071 | 13.507 | 14.897 | 14.689 | 9.507 | 4.806 | 584 |

Ambele treceri 4 trec regula inițială de livrare pe domenii. După examinarea regresiei toolVSS, am adăugat **o verificare suplimentară pentru versiunea implicită**, ulterior selecției. Dacă o sursă întreagă de dezvoltare trece de la reușite la zero, păstrăm modelul precedent în pagina principală. Această decizie de produs este retrospectivă. Scorurile, selecția experimentului și lista de modele din comparație rămân intacte. Nu căutăm altă trecere pe test.

La toolVSS, `talk-reference-unknown` cade de la 78/120 la 0/120, iar `talk-reference-object` de la 42/222 la 0/222 pe dezvoltare, toate domeniile acelei surse incluse. La wireVSS rămân 4/120 și 7/222. În supliment, wireVSS T4 rezolvă 408/468 cereri despre identitate, față de 468/468 anterior. Cele două traversări ajută la unele legături și lasă probleme serioase la identificarea rolului și a persoanei. Investigăm observațiile cu sursă din bibliotecă independent de testul datelor simulate.

## SimulatedConversation · progres după review

[Probele separate cu Terra](experiments/dialogue-capabilities/policy.md) au dat 14/24 reușite. Avem martori executabili pentru 17, inclusiv cele 14. În trei cazuri cu soluție demonstrată alegerea apelurilor a greșit. Celelalte șapte cereri au expus trei răspunsuri parțiale, două mulțimi fără raportor, o proprietate implicită fără referință și o valoare istorică indisponibilă. Interfața profesorului cere oprire după o replică. Chiar când executăm direct cele două raportări, se vede doar ultima. Lacunele rămân distincte de schimbările simulatorului. Job `job-64136b90e1a8`, 89 apeluri, 0,145467 USD.

[Primul lot de desen](https://github.com/ml-circuits-research/sop-llm-dataset/tree/441b34d1/dataset/assistant/simulated-conversation-human-terra-actor-board-v1) a atins 28/30 obiective. Din 102 cereri încercate, în sesiunile păstrate au fost 93. [Evaluarea independentă pe tură](https://github.com/ml-circuits-research/sop-llm-dataset/tree/441b34d1/dataset/assistant/simulated-reviews-v1/simulated-conversation-human-terra-actor-board-v1) și reluarea au produs 91 ținte, 1 context și 1 anulare. Estimare 0,400 USD, 0,0044 USD pe țintă înainte de îmbinarea modulelor. Datele și verdictele sunt separate. O cerere de Undo urmat de Redo în aceeași tranzacție a fost refuzată, iar cele două cereri separate au funcționat.

Jobul de conversații a întâlnit un răspuns HTTP 503 după zece sesiuni și a fost reluat cu același ID și aceleași răspunsuri salvate. Evaluarea independentă cu Sol în rolul utilizatorului continuă în paralel. Reproducerea filtrului se face cu [seal_reviews.py și curate.py](experiments/simulated_conversation/training.md). Urmează compararea controlului cu continuarea pe exemplele verificate, la același buget.

## Versiune publicată · 14:22 CET

[Demo](https://ml-circuits-research.github.io/nlu-demo/) și [comparație](https://ml-circuits-research.github.io/nlu-demo/model-comparison/) la [3a4296d](https://github.com/ml-circuits-research/nlu-demo/commit/3a4296d), versiunea `d22bdf7ffa39d8d0`. Am verificat direct pe Pages SHA-256 `a8997e1ef1d39951978aa5ac8a90f9f41c4fb89b64769d3c30b5b6afb275ed08` pentru toolVSS, 2.266.735 octeți. wireVSS rămâne varianta cu 66 și indicii. Sunt disponibile și cele șase modele anterioare în comparație.

[Regula de publicare](experiments/references/release.md) păstrează ambele domenii cel puțin la nivelul versiunii instalate. Din curba completă de dezvoltare am ales trecerea 7 la toolVSS, 13.711/20.604 în loc de 12.653, desen 8.563/11.506 față de 7.610, dialog 4.514/8.197 față de 4.488. Pentru experiment, trecerea 8 rămâne cea cu maxim total și pierde 186 cereri de dialog față de versiunea veche. [Verificarea în browser](experiments/references/release-results.json) acoperă 57 de cereri și 126 de apeluri. Nicio etapă de selecție nu folosește testul.

### Ce reușesc versiunile publicate pe testul comun

| Model cu 66 de operații | Desen, 14.959 cereri | Dialog, 14.013 cereri | Sesiuni mixte complete |
|---|---:|---:|---:|
| [toolVSS publicat, trecerea 7](experiments/references/results/release-toolVSS-test.json) | 10.150 · 67,85% | 7.217 · 51,50% | 0/240 |
| [wireVSS din demo](experiments/compare/results/continued/typed-wireVSS-domains.json) | 11.289 · 75,47% | 7.079 · 50,52% | 0/240 |

Rezultatul este efectul strict cu starea proprie pe același test deja consultat. La toolVSS, câștigul pe dezvoltare s-a confirmat mai ales la desen. Cele 240 de conversații cer toate cele 12 etape corecte. Succesul pe cerere nu arată cât de coerent se poartă un dialog complet. Niciunul dintre aceste modele nu a fost antrenat cu SimulatedConversation.

## Unde se pierd conversațiile · măsurare intermediară la 14:44 CET

În runda cu două traversări ale legăturilor SOP, [verificare pe dezvoltare](experiments/references/results/twice-interim-entry.json) cu `python experiments/references/entry_errors.py "$R"/seed-731/twice-toolVSS/4 "$R"/seed-731/twice-wireVSS/3`. La 8.197 cereri de dialog rezultatele sunt provizorii. Datele simulate nu au intrat în aceste antrenări.

| Model | Desen / 11.506 | Dialog / 8.197 | Ratate după o diferență deja prezentă | Ratate de la o stare comparabilă |
|---|---:|---:|---:|---:|
| toolVSS trecerea 4 | 9.507 (82,6%) | 4.806 (58,6%) | 1.974 | 1.417 |
| wireVSS trecerea 3 | 10.388 (90,3%) | 4.797 (58,5%) | 1.981 | 1.419 |

La wireVSS, în 1.364 dintre cele 1.981 de ratări cu diferență la intrare, replica afișată este exact cea așteptată, dar efectul global rămâne greșit. La toolVSS sunt 1.406/1.974. Comparăm proiecția stării folosită de evaluator. Nu putem atribui toate aceste erori exclusiv trecutului. Cu intrare comparabilă, cele mai multe prime abateri de la referință sunt alegerea replicii sociale (768 la wireVSS, 780 la toolVSS) și tipul sau rolul unei entități (603 și 589). O etichetă socială diferită poate fi rezonabilă. La entități, o eroare de tip se poate propaga.

**Risc la publicare.** În supliment, wireVSS trecerea 3 scade la 215/468 de cereri despre identitate față de 468/468 în demo, în timp ce căutarea în bibliotecă rămâne la 244/250. În 27 din 36 de sesiuni există o eroare. De exemplu, pentru „Ted lives in Monaco”, modelul caută persoana cu numele Monaco. După aceea, o întrebare referitoare la Ted rămâne fără informația necesară. Păstrăm vizibil acest cost la comparația de versiuni și accesul la modelul anterior. Nu am înlocuit modelele pe baza acestor rezultate intermediare.

## Review validat · SimulatedConversation

**Ce este confirmat la 82717b84.** [Recalcularea pe cele trei module originale](experiments/simulated_conversation/legacy-audit.json) se reproduce cu `python experiments/simulated_conversation/legacy_audit.py ../sop-llm-dataset/dataset/assistant`. Sunt cinci obiective repetate cu trei profesori și același utilizator Haiku. Cele 15 încercări au costat estimativ 3,371 USD. Din 157 de cereri încercate au rămas 40 în sesiuni cu scop final atins. Reviewerul a notat 25 bune, 6 ambigue și 9 greșite. Acestea sunt judecățile sale, verificate ca distribuție și confruntate cu urmele. Randamentul inițial este 25/157 (15,9%), 0,135 USD pe cerere bună înainte de deduplicare. Avem 22 de intrări distincte bune. Păstrăm lotul vechi ca regresie, în afara antrenării.

* Toate cele 135 de referințe din 70 de apeluri executate erau disponibile. 69 au rămas în tranzacții confirmate. Un Undo a fost anulat. În toate cele 59 de decizii de după refuz, starea văzută de politica locală a fost identică. O reparație dependentă de mesajul ascuns nu poate deveni țintă. Păstrăm doar programul final dacă poate fi refăcut direct. Pentru învățarea reparării propriu-zise ar trebui un fir de refuz observabil și în browser.
* La `8f36fb8c` T4, T7 și T10 au fost 30 de refuzuri la rezolvarea pronumelui, 6 la rol secundar și 3 ieșiri invalide. Descrierea operației trebuie investigată. Un posesor și un rol existent pot fi legate prin `frame-link`. La T8, `where` marchează `place`, iar faptul este scris în `city`. Indiciul rămâne o posibilitate. Biblioteca poate ajuta la `carpenter`, dar testăm acea schimbare independent.
* La T2 în `37340887` și `6a5ab884`, intrarea este identică și desenul final coincide. Diferă răspunsul și `host.clock.last`. Unificarea automată doar după aspectul desenului ar putea ascunde diferențe observabile. T0 este duplicat la toate cele trei diagrame. Cel puțin un mesaj notat bun, `32211b21` T4, merită o a doua opinie asupra rolului, fiindcă omul îi atribuie asistentului identitatea Ion.
* Lipsa omului din rol este observabilă. Cheile ambigue din transcriere, erorile interne și absența unei vederi a diagramei sunt cauze posibile. Nu avem încă o măsurare care să le izoleze. Cele cinci obiective originale nu includ niciun succes la persoane. În pilotul ulterior cu Terra la utilizator scenariul persoanelor a reușit.

### A doua verificare independentă a celor 40 de ture

Un agent a citit cererile și stările publice înaintea programelor, fără acces la primul verdict. Am legat [cele 40 de decizii motivate](https://github.com/ml-circuits-research/sop-llm-dataset/tree/5980ff23/dataset/assistant/simulated-reviews-v1/legacy-pilot-control) de sesiunile și pozițiile originale. Primul review dă 25 bune, 6 ambigue și 9 greșite. Al doilea dă 24, 5 și 11. Acord exact la 34/40 (85%). Ambii ar păstra 23/40, adică 20 de intrări distincte după eliminarea dublurilor. Fără o evaluare umană independentă, această concordanță nu dovedește că restul etichetelor sunt corecte.

Cele [șase dezacorduri](experiments/simulated_conversation/legacy-audit.json) contează. La `8f36fb8c/T3`, „based in Dublin” nu stabilește domiciliul fără echivoc. La `32211b21/T4` întrebarea despre Taiwan este corect rezolvată, dar utilizatorul inversează mai întâi identitățile. La `a715d35d/T3`, inspecția nodului este potrivită, însă cererea repetă o eroare tehnică transmisă omului. Toate cele 40 rămân excluse de la antrenare. Pentru materialul nou, punem verdictul pe cererea întreagă, inclusiv rolul și răspunsul vizibil.

### Rezultat după corecțiile simulatorului · 14:38 CET

[Codul verificării](experiments/simulated_conversation/recheck.py) și [numărătorile](experiments/simulated_conversation/recheck-pairs.json) se reproduc prin `python -B experiments/simulated_conversation/recheck.py ../sop-llm-dataset/dataset/assistant`. [Date și verdicte](https://github.com/ml-circuits-research/sop-llm-dataset/tree/24d6c085/dataset/assistant) pentru aceleași cinci obiective cu Sol și Terra drept asistenți. Identitatea celor cinci obiective s-a verificat și direct pe fișierele de rulare. Sonnet este blocat de pworker până la 19 decembrie 01:00 CET. Îl raportăm separat când este disponibil.

| Utilizator simulat | Sesiuni cu scop atins | Cereri acceptate / încercate | Refuzuri | Cost estimat total | USD / acceptată |
|---|---:|---:|---:|---:|---:|
| Haiku în pilotul inițial | 3/10 | 15/104 · 14,4% | 194 | 1,026 | 0,0684 |
| Terra după modificări | 10/10 | 67/73 · 91,8% | 39 | 0,663 | 0,0099 |

**Acesta este randamentul producerii de exemple.** Modelele locale nu au fost implicate. Am schimbat rolurile, vizibilitatea, oprirea refuzurilor și instrucțiunile. Evaluatorii diferă între ediții. Sumele includ cererile eșuate și exclud evaluarea offline. Niciuna din aceste diferențe nu poate fi atribuită izolat unui model. Nu au apărut inversări de rol. Instrucțiunea de a cere câte o proprietate a eliminat întrebările duble, deci nu demonstrează că problema ultimului răspuns a dispărut.

Sol are 33/39, cu șase tranzacții anulate. Terra are 34/34 în conversații separate cu același model și la utilizator. Pe 18 intrări inițiale identice, ambele au reușit la 15 și doar Terra la trei. De exemplu, la „What do you remember my carpenter’s name is?” Terra a răspuns „Julia.”, Sol a repetat același apel refuzat. Toate tranzacțiile au fost reluate. După deduplicare, cele 52 de exemple conțin 155 decizii cu STOP și rămân numai pentru verificări. [Blocarea la pregătire și la antrenare](experiments/augmentation/freeze.py) refuză întregul pilot, inclusiv repetările lui.

### Următoarea măsurare, fixată înainte de generare

* Pentru antrenare folosim separat două loturi istorice cu alte obiective (147 exemple după controlul complet), apoi 60 de sesiuni noi cu câte trei scopuri din fiecare dintre cele 20 de familii și 30 de sesiuni pentru 15 familii de editare. La fiecare rulare, Terra simulează utilizatorul și profesorul în conversații independente. Validarea de către un al treilea evaluator este obligatorie. Măsurăm acoperirea celor 66 de operații după filtrare. Un obiectiv ratat rămâne în numitor.
* Pentru evaluare rezervăm 176 sesiuni, câte 44 de obiective pentru referințe, corecturi, reveniri și cereri compuse. Sol joacă omul, Terra alege apelurile. La 44 de sesiuni independente, eroarea standard maximă a unei proporții binare este 7,54 puncte, aproximativ ±15 puncte la 95%. Este o alegere de precizie pentru o primă probă. Numărul de sesiuni valide poate fi mai mic. Raportăm intervalele pereche pe sesiuni și câte cereri chiar au exersat fiecare abilitate. Nu le deducem din numele obiectivului.
* Estimarea inițială pe baza lotului Terra, 0,212 USD/5 sesiuni, dă circa 3,81 USD pentru 90 de sesiuni și 7,45 USD pentru 176 înainte de diferența de tarif pentru Sol în rolul omului. Raportăm costurile efective și întreruperile. Datele de evaluare se țin separat, cu alte nume, scopuri și configurații. Rularea pe dezvoltare rămâne criteriul de selecție. Testul de transfer nu alege trecerea sau ponderea exemplelor.

### Jurnalul colectării · 14:50 CET

| Scop | Identificator pworker | Obiective planificate | Utilizator / profesor |
|---|---|---:|---|
| Repetare cu Sol, terminată | `job-e7965222236f` | 5 | Terra / Sol |
| Repetare cu Terra, terminată | `job-149e1e41e98a` | 5 | Terra / Terra |
| `actor-conversation` pentru antrenare | `job-5d8ef39a7091` | 60 | Terra / Terra |
| `actor-board` pentru antrenare | `job-002c7e692315` | 30 | Terra / Terra |
| `new-dialogue-transfer` pentru evaluare | `job-ce2fc88d59d5` | 176 | Sol / Terra |

Rulările folosesc [codul de la b4a4cdc3](https://github.com/ml-circuits-research/sop-wireVM/tree/b4a4cdc3/experiments/simulated_conversation), trei colecții distincte în stocarea externă și export separat în sop-llm-dataset. Folosim `sop-result`, 12 ture posibile, cel mult 12 operații pe tură, două sesiuni în paralel în fiecare lot, fără GPU. Mai întâi am verificat patru sesiuni de transfer, una per familie, apoi am reluat aceeași rulare până la numărul prestabilit. Toate patru au ajuns la scop. Au apărut și întrebări cu două răspunsuri dintre care doar unul a fost afișat. Se evaluează fiecare dintre aceste cereri, fără a modifica schema sau setul după ce vedem rezultatele.

[Manifestul de transfer](experiments/simulated_conversation/transfer.md) are SHA-256 al obiectivelor `d2e0f8cabfd0c21a0f082e0e2a80144693efca53690e96edf1ba0f4fc10ed84e`. Sunt 176 de obiective distincte dar numai 14 structuri după normalizarea numelor și valorilor. Numele rezervate nu se suprapun cu inventarele declarate pentru simulator. Această separare nu dovedește că fiecare cuvânt este absent din corpusul istoric. [Controlul de admitere](experiments/augmentation/transfer/README.md) verifică și intrările vizibile, sesiunile, actorii și etichetele de categorie.

Programarea locală `wirevm-recheck-sonnet.timer` încearcă cele cinci replicări rămase la 19 decembrie 01:05 CET prin pworker. Presupune că mașina și serviciul sunt disponibile, iar protocoalele nu s-au schimbat. La revenire, verificăm exportul și verdictul înainte să includem rezultatele cu `recheck.py --with-sonnet`. Sonnet avea și alt protocol de ieșire în primul pilot. Costul și randamentul lui se raportează separat.

### Ordinea după review

1. Înainte de noi loturi, transcript cu roluri explicite pentru utilizatorul simulat, diagrama publică așa cum se vede, răspuns obișnuit la eșec, fără erori interne. Oprim o tură la a doua respingere a aceleiași propuneri pe același prefix. Executorul anulează integral tranzacția. Reluarea istorică păstrează protocolul vechi.
2. Revizuire pe tură cu judecător independent. Verificăm rolul, cererea, starea, schimbările și textul livrat. Respingerile în buclă nu devin ținte. Istoricul valid necesar poate rămâne context. Cereri identice cu același efect acceptat primesc un singur program, întâi cel mai scurt și la egalitate ordinea canonică SOP. La diferențe de stare sau răspuns neverificate păstrăm conflictul pentru analiză și eliminăm supravegherea contradictorie. Raportăm exemplele înainte și după selecție.
3. Separăm replicarea celor cinci obiective la cei trei profesori de generarea diversă. Repetăm pe aceleași obiective, raportăm costul total cu eșecuri, cererile acceptate pe toate încercările și pe cele reținute. Dacă furnizorul lipsește, raportăm perechile efectiv executate. Schimbarea utilizatorului și a protocolului împreună măsoară efectul întregului pachet. Nu atribuim câștigul unei singure cauze.
4. Dacă randamentul crește, fixăm anterior numărul de sesiuni pornind de la randament, cost și intervalele de încredere la nivel de sesiune. Separăm antrenarea de evaluarea cu alt utilizator, obiective, nume, substantive și configurații independente. Includem corecturi, referințe, reveniri și cereri compuse. Pentru fiecare categorie măsurăm starea proprie și reluarea de la starea corectă, cu diferențe pereche. Păstrăm dezvoltarea obișnuită drept control și verdictele reale ale proprietarului separat.
5. Cele două loturi deja în curs la primirea review-ului sunt surse istorice, păstrate separat. Publicăm selecția și acoperirea pe fiecare operație. Folosim pentru comparația de antrenare numai exemple trecute prin regulile de mai sus. Comparăm [două continuări controlate](experiments/augmentation/README.md) la fiecare model, inclusiv ponderea simulărilor. Măsurăm aceeași variantă de arhitectură și același meniu. Scopul testului este transferul la conversații independente fără regresii pe cele două domenii obișnuite.
6. Inventar separat cu câteva obiective pe tip de discuție pentru Terra. Distingem lipsa unei operații, contract neclar, stare insuficientă, alegere greșită sau răspuns incomplet. Verificăm rolurile comune mai multor persoane, clarificările, păstrarea unei setări implicite, confirmarea fără modificări, întrebările despre diagramă, numărarea, comparațiile, editările de săgeți și raportarea mai multor valori. Extensiile de meniu rămân experimente distincte.

## Date de conversație · 18 decembrie

Proprietarul a aprobat antrenarea pe simulări. Păstrăm separat sesiunile originale și verdictele pe fiecare cerere. Antrenăm numai pe efecte verificate prin reluare, deducibile din informația publică de la acel pas. Excludem obiectivele private, reparațiile dependente de erori ascunse și conceptele rezervate. O corectură la final nu justifică greșelile anterioare.

[Terra ca utilizator și Sol la comenzi](https://github.com/ml-circuits-research/sop-llm-dataset/tree/fe2ac1a7/dataset/assistant/simulated-conversation-human-terra-sol-v1) au atins 4/5 obiective, față de 2/5 când Haiku a jucat utilizatorul. Avem 29 de cereri în cele patru sesiuni, dintre care trei tranzacții anulate. Verificăm separat ce se poate învăța din restul. Măsurăm diversitatea și exemplele lipsă pe operație. Extindem mai întâi dialogurile cu cerințe diferite, inclusiv corecturi și reveniri la subiect. O operație nouă cere o lipsă demonstrată prin executor și păstrarea vechilor contracte.

Comparăm pe ambele arhitecturi două continuări din același checkpoint cu optimizatorul salvat. Aceeași ordine de bază, buget egal de actualizări, exemple obișnuite la control pe locurile simulărilor. Alegem doar pe dezvoltare, raportăm separat dialog și desen. Nu amestecăm în această comparație modificări ale grafului sau ale meniului.

La prima verificare manuală a programelor și răspunsurilor am păstrat 23/29 cereri ca ținte (66 decizii cu STOP), din care cinci au avut o încercare nereușită și au trecut apoi reexecuția fără acel feedback. [Verdicte separate](https://github.com/ml-circuits-research/sop-llm-dataset/tree/47647e4a/dataset/assistant/simulated-reviews-v1). Este o inspecție directă a agentului după pilot. Luna nu a emis niciun verdict, întrucât pworker a atins limita locală de apeluri. În trei cereri cu două proprietăți, mentorul a citit ambele valori și doar ultima a ajuns în răspuns. Aceste ture furnizează context. Trei tranzacții anulate sunt excluse. Folosim [procedura de reluare](experiments/simulated_conversation/training.md).

### Două rezultate verificate separat

[Raportarea mai multor valori](experiments/paired-report/README.md) a pierdut prima valoare în toate cele 18 controale cu nume și oraș. Singurul raportor de constatări din meniul de 66 operează cu o singură constatare. Într-o copie izolată, `tool.dialog-report-pair` a publicat răspunsurile complete în cele trei cazuri din primul pilot, cu legături către faptele corecte. Stările și continuările s-au păstrat. Meniul actual rămâne reproductibil. O nouă ediție trebuie să păstreze operațiile și exemplele vechi, să verifice dovezile ambelor afirmații și să aibă exemple pozitive și de contrast înainte de antrenare.

[Observațiile despre categoria unui rol](experiments/role-observations/README.md) provenite din bibliotecă încap pe toate cele 871.051 de cereri brute de antrenare și 20.604 de dezvoltare. Maximul este 202, respectiv 164, din 256 de poziții. Măsurarea verifică spațiul și proveniența. Efectul asupra învățării rămâne de măsurat separat.

## Starea rundei la 14:15 CET

Avem 6/6 antrenări selectate și 6/6 evaluări autonome pe testul obișnuit. Am terminat și cele 18/18 verificări suplimentare (redenumire, deplasare catalog, deplasare sesiune). Aceste proporții măsoară lucrările terminate în runda cu un singur pas pe legături. Ținta de 90% rămâne deschisă.

| Variantă | Desen dev (11.506) | Dialog dev (8.197) | Desen test (14.959) | Dialog test (14.013) |
|---|---:|---:|---:|---:|
| wireVSS publicat, 66 cu indicii | — | — | 75,5% | 50,5% |
| wireVSS control | 82,6% | 59,4% | 72,2% | 43,1% |
| wireVSS adrese separate | 83,8% | 63,9% | 71,9% | 50,2% |
| wireVSS un pas pe legături | 83,2% | 61,4% | 73,7% | 47,6% |
| toolVSS publicat, 66 cu indicii | — | — | 54,7% | 36,9% |
| toolVSS control | 64,8% | 52,7% | 56,4% | 37,7% |
| toolVSS adrese separate | 63,6% | 50,1% | 56,6% | 40,0% |
| toolVSS un pas pe legături | 76,4% | 52,5% | 69,9% | 47,1% |

[Rezultate pe modele](experiments/references/results/round/) · [protocol și reproducere](experiments/references/README.md). La selecție intră și 901 cereri suplimentare. Cele 240 de dialoguri mixte se măsoară separat. Cifrele pe datele de antrenare din paragraful următor sunt exacte pe program pe parcursul trecerii, cu pașii anteriori corecți, calculate de [funcția de antrenare](experiments/editor/wire_fit.py). Pe dezvoltare și test modelul rulează singur și măsurăm efectul.

La wireVSS cu un pas, între trecerile 2 și 3 potrivirea pe antrenare urcă de la 804.261 la 825.473 din 904.035 prezentări, în timp ce succesul autonom pe dezvoltare cade de la 15.473 la 14.837 din 20.604. Dintre cele 636 de pierderi nete, 451 sunt la dialog. Este un semn că potrivirea mai bună pe exemple nu se transferă uniform. Oprirea după prima scădere, o singură inițializare și lipsa unei comparații pe volume diferite nu permit concluzia că am atins limita datelor sau a modelului.

## Decizia următoare pe legăturile SOP

Prin pworker, `gpu-19c9189ed74a`, [wireVSS cu un pas](experiments/references/results/round/linked-wireVSS-731-selection.json) a rezolvat 12.662, 15.473 și 14.837 din 20.604 cereri de dezvoltare. Am oprit la prima scădere și am păstrat trecerea a doua. Comparativ cu adresele separate (15.711), pierde 60 de cereri de desen și 197 de dialog și câștigă 19 din suplimente. La [toolVSS](experiments/references/results/round/linked-toolVSS-731-selection.json), am păstrat trecerea 8, cu 13.762/20.604, față de 11.972 cu adrese separate. La trecerea 9 a scăzut la 12.092. Nu alegem modele pentru demo pe aceste numere.

**Experiment separat, fixat înainte de antrenare.** După verificarea rundei cu un pas, încercăm doi pași pe aceleași referințe. Unicul lucru schimbat este distanța direct accesibilă într-un fir. Reutilizăm aceleași ponderi pe ambele treceri prin graf. Nicio listă de cuvinte, etichetă, nouă observație sau regulă de alegere. La fiecare decizie refacem calculul pentru prefixul vizibil. Modelul alege și execută apelurile pe starea proprie.

Comparația este cu modelul cu un pas din aceeași familie. Antrenăm din aceeași inițializare, pe aceeași ordine, cu aceeași regulă de oprire după o trecere completă fără creștere și păstrăm cel mai bun efect global pe dezvoltare. Raportăm separat desen, dialog, suplimente și controlul cu rotația legăturilor. Verificăm paritatea înainte de lansare. Dacă eticheta ajunge în reprezentarea săgeții, dar alegerea nu urmărește destinația, distanța singură nu explică problema.

**Jurnal anterior, doi pași în curs la 14:15.** [Verificarea exportului](experiments/references/results/twice-parity.json), pworker `gpu-b532505d2584`, a dat aceleași alegeri și domenii admise în Python și JavaScript pentru toate cele 42 de decizii pe model. Abaterea maximă între scoruri este sub 0,000002. Antrenarea pereche `gpu-d247d60da378` a pornit după verificarea inițializării și a amprentei datelor. Singurul parametru schimbat este numărul de pași din graf. În timpul verificărilor de adresare cu un pas, calculul mesajelor în JavaScript a trecut într-o funcție comună ambelor variante. Pentru [deplasarea catalogului toolVSS](experiments/references/results/round/linked-toolVSS-731-catalog.json), rezultatele noii implementări la un pas coincid cu traseele dinaintea modificării pe toate cele 20.604 de cereri. Verificarea exclude numai durata. La prima trecere, toolVSS a rezolvat 10.200 și wireVSS 14.489 din 20.604 pe dezvoltare, față de 7.990 și 12.662 la prima trecere cu un pas. Pe a doua trecere, toolVSS a urcat la 13.071. Aceste cifre sunt intermediare.

La cele [240 de conversații mixte](experiments/references/results/round/) toate cele șase variante au pierdut toate sesiunile până la pasul opt inclusiv. Cu un pas de propagare, după primele șase cereri rămân perfecte 129/240 la toolVSS și 128/240 la wireVSS. După săgeata de la pasul șapte rămân 8, respectiv 10. Ștergerea de la pasul opt pierde și acele sesiuni. Rapoartele `*-panel.json` separă răspunsurile corecte la fiecare pas de secvențele încă perfecte. Verificarea pe aceleași 240 de sesiuni este strictă.

### Evaluare autonomă cu un pas pe referințe

[wireVSS, test complet](experiments/references/results/round/linked-wireVSS-731-test.json) · [diferențe pe operație](experiments/references/results/round/linked-vs-separate-wireVSS-test.json) · [metodă](experiments/references/README.md#differences-by-reference-operation). Testul a fost consultat anterior și servește drept diagnostic. Comparăm cu adresele separate. Intervalele sunt calculate în perechi pe sesiuni, pentru o singură inițializare.

| Model | Domeniu | Adrese separate | Un pas pe legături | Diferență în puncte și IC 95% |
|---|---|---:|---:|---:|
| wireVSS | Desen | 10.761/14.959 (71,94%) | 11.025/14.959 (73,70%) | +1,76 [0,67, 2,87] |
| wireVSS | Dialog | 7.036/14.013 (50,21%) | 6.673/14.013 (47,62%) | −2,59 [−3,79, −1,40] |
| toolVSS | Desen | 8.461/14.959 (56,56%) | 10.450/14.959 (69,86%) | +13,30 [12,01, 14,58] |
| toolVSS | Dialog | 5.606/14.013 (40,01%) | 6.603/14.013 (47,12%) | +7,12 [5,76, 8,46] |

wireVSS a câștigat 272 de cereri care încep prin deplasare relativă și 144 prin poziționare la coordonate. A pierdut 157 de răspunsuri din catalog și 99 de cereri care încep prin rezolvarea unui pronume. Gruparea după operația așteptată descrie tipul cererii. O eroare poate proveni și din starea anterioară. Nicio sesiune din panoul separat de 240 nu a trecut toți cei 12 pași. wireVSS publicat cu indicii rămâne mai bun pe ambele domenii.

[toolVSS, test complet](experiments/references/results/round/linked-toolVSS-731-test.json) · [diferențe pe operație](experiments/references/results/round/linked-vs-separate-toolVSS-test.json). La selectarea a două noduri urcă de la 20 la 597 din 703. La plasare relativă urcă de la 143 la 612 din 660. La legarea unei relații urcă de la 2.231 la 2.848 din 6.517. În suplimente scade de la 306 la 234 sesiuni integral rezolvate din 397. Pe panoul mixt rămâne la 0/240.

La [redenumirea declarațiilor toolVSS](experiments/references/results/round/linked-toolVSS-731-rename.json) pe dezvoltare, dialogul scade de la 4.302 la 2.524 reușite din 8.197. La [wireVSS](experiments/references/results/round/linked-wireVSS-731-rename.json), după redenumire rămân 2.782/8.197. Modelele încă depind de numele declarațiilor.

### Unde se pierde alegerea

[Audit pe dezvoltare](experiments/references/results/pointer-audit-731.json) cu ponderile alese, pworker `gpu-6d1082a93049`. Toate cele șase exporturi au reprodus amprentele. Pe cele 42 de decizii verificate per model coincid alegerile și măștile Python–JavaScript. La fiecare decizie impunem prefixul corect și lăsăm modelul să aleagă operația. Numărăm cererile pentru care toate operațiile, inclusiv oprirea, coincid și fiecare combinație de argumente corectă se află între primele k. În produs se execută o singură combinație. Acoperirea la k mai mare arată ce alternative merită studiate.

| Model cu un pas | Domeniu | Prima alegere | Primele 4 | Primele 8 | Prima alegere cu destinații permutate |
|---|---|---:|---:|---:|---:|
| toolVSS | Desen din 11.506 | 10.024 | 11.450 | 11.470 | 3.754 |
| toolVSS | Dialog din 8.197 | 5.796 | 6.772 | 7.222 | 1.473 |
| wireVSS | Desen din 11.506 | 10.290 | 11.415 | 11.426 | 5.616 |
| wireVSS | Dialog din 8.197 | 6.326 | 7.325 | 7.820 | 1.525 |

Pe dialog, prima abatere apare înainte de orice rezultat intermediar la 2.366/2.401 ratări toolVSS și 1.871/1.871 wireVSS. La wireVSS, 835 sunt alegerea replicii din catalog, 763 tipul entității și 260 rolul ei. O memorie actualizată exclusiv după primul apel nu aduce informație la aceste decizii. În controlul de conectivitate am mutat 4.463.769/6.571.020 destinații între fire de același tip vizibile la aceeași decizie. Scăderea confirmă că ambele modele folosesc legăturile. [Pe 84 de perechi de întrebări despre câmpuri](experiments/references/results/linked-marker-pairs.json), ambele efecte sunt corecte pentru 48 perechi la toolVSS și 84 la wireVSS. Fără marcaje ambele au 0 perechi complet corecte. Această probă restrânsă folosește câmpuri cunoscute.

Pe stări de intrare cu aceeași proiecție, la [toolVSS](experiments/references/results/linked-toolVSS-retry-safety.json) reîncercarea rezolvă 62/99 refuzuri de desen, dar 32 produc editări greșite. La [wireVSS](experiments/references/results/linked-wireVSS-retry-safety.json) rezolvă 35/65, cu 25 de editări și 2 selecții greșite. Un candidat util în primele 8 cere o alegere mai bună înainte de execuție.

## Merită reîncercată o comandă refuzată?

**Păstrăm refuzul în produs.** [Am verificat sursa](experiments/references/results/current-literal.json) pentru toate argumentele acoperite de declarația `currentLiteral`. Din 523.237 de poziții admise de tip la 9.461 de decizii de dezvoltare au rămas 59.648 după verificarea sursei. Toate țintele rămân disponibile aici și la cele 415.719 alegeri de antrenare. Aplicat singur, acest filtru nu a schimbat nicio reușită la toolVSS cu adrese separate.

În [reluarea autonomă](experiments/references/results/separate-toolVSS-retries.json), după un refuz am încercat până la opt combinații ordonate de model pentru aceeași operație. La toolVSS cu adrese separate, desenul urcă de la 7.313 la 7.739 din 11.506 cereri, cu 3,70 puncte procentuale (IC 95% 3,36–4,06). La dialog recuperează 6/8.197. La [wireVSS](experiments/references/results/separate-wireVSS-retries.json), din 20.604 cereri, câștigul net este 20 (18 desen și 2 dialog), adică 0,097 puncte (IC 95% 0,048–0,165). Nici aici nu s-a schimbat scorul la filtrarea după sursă. Modelele rămân înghețate. Beneficiul scorului ascunde costul transformării unor refuzuri în acțiuni eronate.

În [verificarea separată](experiments/references/README.md#is-a-refused-edit-safer-than-a-retry) am reluat fiecare refuz pornind de la starea modelului inițial. Tabelul cuprinde doar cazurile în care proiecția de la intrare corespunde referinței. Nu propagăm efectul reîncercării către cererea următoare.

| Model cu adrese separate | Refuzuri la desen | Rezolvate după reîncercare | Desen schimbat greșit | Selecție schimbată greșit |
|---|---:|---:|---:|---:|
| [toolVSS](experiments/references/results/separate-toolVSS-retry-safety.json) | 1.326 | 420 (31,7%) | 879 | 27 |
| [wireVSS](experiments/references/results/separate-wireVSS-retry-safety.json) | 37 | 15 (40,5%) | 16 | 6 |

## Alegerea săgeții când se schimbă doar identificatorul intern

[Procedura și comanda](experiments/references/README.md#does-the-pointer-follow-a-connection) · [rezultate cu adrese separate](experiments/references/results/separate-edge-rotation.json). În cele 1.375 de comenzi de dezvoltare cu trei săgeți, ținta inițială apare de 685 de ori prima, de 690 de ori a doua și niciodată a treia. La antrenare ordinea este deja amestecată. În 1.373 de cereri apare în valorile cititorului eticheta unei singure destinații, cea cerută.

Am rotit destinațiile între identificatorii celor trei săgeți păstrând desenul vizibil și cererea. Fiecare cerere a fost executată de trei ori, inclusiv în forma inițială. Executorul a recalculat efectele de referință. Selecția modelelor rămâne cea de pe dezvoltarea completă.

| Variantă | Efect corect inițial din 1.375 | Efect corect pe 4.125 de rulări | Același ID la toate rotațiile din 1.375 | Urmărește ținta de trei ori din 1.375 |
|---|---:|---:|---:|---:|
| [toolVSS publicat cu indicii](experiments/references/results/published-edge-rotation.json) | 551 | 1.341 (32,5%) | 1.367 | 0 |
| [wireVSS publicat cu indicii](experiments/references/results/published-edge-rotation.json) | 422 | 1.367 (33,1%) | 1.297 | 1 |
| [toolVSS de control](experiments/references/results/control-edge-rotation.json) | 462 | 1.332 (32,3%) | 1.368 | 0 |
| [wireVSS de control](experiments/references/results/control-edge-rotation.json) | 461 | 1.382 (33,5%) | 1.316 | 0 |
| toolVSS cu adrese separate | 473 | 1.334 (32,3%) | 1.367 | 0 |
| wireVSS cu adrese separate | 306 | 1.379 (33,4%) | 1.270 | 0 |
| [toolVSS cu un pas](experiments/references/results/linked-edge-rotation.json) | 525 | 1.366 (33,1%) | 1.375 | 0 |
| [wireVSS cu un pas](experiments/references/results/linked-edge-rotation.json) | 491 | 1.369 (33,2%) | 1.361 | 0 |

Ambele modele cu adrese separate au ales operația și ținta corectă în 1.379/4.125 cazuri, aproape de o alegere uniformă între trei săgeți. Discrepanța dintre scorurile inițiale este în mare parte legată de preferința pentru anumite poziții. În graful SOP, `draw.view` indică atât `draw.edge` prin `object`, cât și `draw.node` prin `to`. Un singur schimb de informație între vecini direcți nu transmite eticheta nodului până la reprezentarea locală a săgeții. Rezumatul și atenția pot avea în continuare acces la restul lumii. Merită verificat separat dacă al doilea pas pe aceleași legături ajută la alegere.

## Comparația pe aceleași cereri · 18 decembrie

[Tabelul și metoda completă](comparation.md) · [numărători](experiments/api-diagnostic/results/paired-partial.json) · [cod și comenzi](experiments/api-diagnostic/README.md) la `f57557d3`.

Pe intersecția de 106 cereri din 54 de sesiuni de dezvoltare, Opus a rezolvat 102, Terra 98, Sol 92, wireVSS 67, Sonnet 51, toolVSS 46, Luna 25 și Haiku 12. După reluarea celor 59 de sesiuni disponibile, Opus are 130/136. Sonnet și Opus au atins limitele de cost pe zi ale pworker. Sesiunile neterminate lipsesc din numitor. Pe întregul panou, Sol a rezolvat 123/149, Terra 116/149. Terra a rezolvat 49/60 sesiuni integral, Sol 47/60. Cinci din cele șapte cereri în plus ale lui Sol vin dintr-o singură sesiune de identitate.

În simulare, Sol a încheiat 2/5 sesiuni, Terra 1/5 și Sonnet 2/5 cu prima versiune de instrucțiuni. Am verificat stările și am reprodus apelurile cu același executor. [Edițiile de revizuit](https://github.com/ml-circuits-research/sop-llm-dataset/tree/82717b84/dataset/assistant) rămân separate de antrenare și de evaluare. Contractul `dialog-resolve` acceptă `vm.value`, însă implementarea cere un pronume admis. Sonnet a primit refuzul în 36/106 cereri. Merită declarat explicit în contract și măsurat separat, după comparație.

## În paralel cu antrenarea · apiLLM și SimulatedConversation

Decizia proprietarului din 18 decembrie înlocuiește interdicția istorică din review. La rulare toolVSS și wireVSS nu cheamă LLM-uri nici în caz de eroare. toolLLM este modelul ajustat local și rămâne oprit. apiLLM declară furnizorul extern. Pentru date și evaluare putem folosi LLM-uri, inclusiv ca profesori. Faptele și modificările cerute se verifică prin execuție.

| Etapă | Criteriu și stare |
|---|---|
| A · Executor comun | Un pas, un apel din cele 66 cu indicii, apoi rezultat sau eroare. Maximum 12 încercări. O singură tranzacție, aceleași dovezi. În proba inițială am măsurat separat istoricul. Strategia curentă primește exclusiv cererea, starea publică și rezultatele curente. Serverul folosește pworker. |
| B · Dezvoltare | Măsurăm costul inițial și fixăm eșantionul înainte de scor. Aceleași sesiuni pentru wireVSS publicat și apiLLM cu și fără istoric. Efecte autonome, suprapunerea reușitelor, reparații, cost și cauze la eșecurile comune. Fără test. |
| C · Interfață | Proprietarul a extins cerința la ambele pagini. Alegere externă explicită, implicit locală. Chei ale utilizatorului în browser. Export cu apeluri, rezultate și verdict, fără chei. |
| D · Pilot după B | Un interlocutor cu scop privat și un asistent separat. Date proprii în sop-llm-dataset, cu stări SOP și pași detaliați, acceptate prin verificarea scopului și reluare. Publicăm cost și diversitate. Excluse din test și din antrenare până la decizia proprietarului. |

Executorul [apiLLM](experiments/api/engine.mjs) folosește aceleași măști și același mecanism de revenire la starea inițială. La eroare reexecută local apelurile acceptate înainte să ceară pasul următor. Ambele servicii au produs apeluri reale prin pworker. Cele șase cereri de cost au necesitat 43 de decizii Luna (0,00955 USD) și 36 Haiku (0,05235 USD). Am explicat rolul operațiilor intermediare în definițiile publice înainte de măsurare. Probele de cost sunt excluse. Am fixat un eșantion de 149 de cereri în 60 de sesiuni întregi de dezvoltare, cu acoperire pentru toate cele 47 de familii și 33 de surse. Alegerea sesiunilor scurte reduce costul și favorizează cererile cu puțină istorie. Proporțiile nu reprezintă tot setul. Amprenta este `4afed1296d0dc9f8cd83fbd34a05f5a98b0069a889e1cf637108a516e0cb498a`.

[Review independent al pilotului](experiments/simulated_conversation/REVIEW.md). Pe cele 40 de cereri păstrate din cele cinci sesiuni, avem 35 de combinații de text și stare publică inițială. Cele 33 de tranzacții confirmate includ patru reparații. Restul de șapte cereri au fost anulate chiar dacă scopurile finale au fost îndeplinite. Datele de simulare rămân separate de antrenare, selecție și test. La verificarea de către reviewer, prima vedere conține doar textul, catalogul și firele publice. A doua leagă fiecare cerere de traseele corespunzătoare.

### Un fir pe decizie

În urma cerinței proprietarului, [apiLLM](experiments/api/single.mjs) primește descrierea stării folosită de toolLLM, cererea, valorile de la cititor, contractele și adresele publice permise la acest pas. Întoarce un singur fir SOP sau `STOP`. Executorul face singur modificările și produce răspunsul. Am păstrat vechea interfață cu funcții exclusiv pentru reproducerea comparației. Un prototip omitea referința la mesajul curent (`$user`). Am corectat lista pentru toate tipurile din masca executorului și am păstrat încercările separat. Testele refuză fire viitoare, mai multe apeluri într-un răspuns, răspunsuri trunchiate și publicarea modificărilor după un pas nereparat.

### Unde se pierde rezultatul pe durata conversației

[Reluarea independentă](experiments/turn-audit/README.md) folosește modelele publicate cu 66 de operații și indicii. În ambele condiții modelul alege fiecare apel și argument.

| Dezvoltare · 20.604 cereri | Starea proprie | Starea corectă înainte de cerere | Recuperate cu program și text deja corecte |
|---|---:|---:|---:|
| toolVSS | 12.245 (59,43%) | 15.309 (74,30%) | 1.964 din 3.064 |
| wireVSS | 15.154 (73,55%) | 17.587 (85,36%) | 1.281 din 2.433 |

O eroare veche rămâne în efectul global chiar și când mesajul actual este rezolvat. Pe cele 120 de clarificări din test, restaurarea stării ajută puțin. Pe starea proprie selecția corectă era imposibil de executat în toate cele 120. Cu starea corectă toolVSS rezolvă 11, wireVSS 14. Trebuie reparate atât înregistrarea, cât și selecția. Aceste 120 de cazuri sunt strict pentru diagnostic.

[Verificarea rolurilor](experiments/role-observations/README.md) a găsit 1.903 cereri cu 35 de cuvinte care nu apăreau ca roluri în antrenare. În 1.612 cazuri biblioteca oferă categoria căutată, dar numai în 312 oferă o singură pereche corectă în întreaga frază. În 388 din 478 de alegeri greșite ale categoriei de către wireVSS, biblioteca are suport pentru categoria necesară și niciun suport pentru cea aleasă. Merită un experiment separat cu o observație SOP publică, cu sursă și toate alternativele. Nu am adăugat-o în această rundă.

## Ce au spus cele două modele externe despre etichete

Am păstrat scorul strict și am adăugat [adnotări separate](https://github.com/ml-circuits-research/sop-llm-dataset/tree/71f04626/dataset/assistant/editor-adjudication-v1) exclusiv pe dezvoltare. Sonnet și Luna au judecat în orb răspunsuri amestecate, apoi au ales independent din întregul catalog. Din 2.100 de cereri sociale, ambele au respins eticheta inițială la 149. La 96 există o alternativă susținută, la 53 lipsește. Celelalte dezacorduri rămân explicite. Am păstrat și cazurile fără verdict în numitor.

| Model publicat cu 66 de operații | Scor strict pe replici sociale | Acceptate semantic | Alternative acceptate | Copii respinse | Verdict incert pe replică |
|---|---:|---:|---:|---:|---:|
| toolVSS | 1.301/2.100 (62,0%) | 1.627/2.100 (77,5%) | 507 | 92 | 237 |
| wireVSS | 1.351/2.100 (64,3%) | 1.643/2.100 (78,2%) | 494 | 105 | 230 |

La prima eroare de tip al entității, cu starea inițială corectă, ambii evaluatori acceptă tipul așteptat și îl resping pe cel ales în 207/225 cazuri toolVSS și 456/483 wireVSS. În 192, respectiv 369 dintre aceste cazuri replica afișată e totuși identică. O replică bună poate ascunde o lume greșită. Aceste rezultate măsoară un subset de erori și nu schimbă alegerea modelelor. [Protocol](experiments/references/README.md#independent-semantic-judgements) și [numărători](experiments/references/results/semantic.json).

## Verificări propuse pentru ținta de 90%

Păstrăm numitorii și scorul strict de la pornire. Un efect local corect, o replică acceptabilă și o sesiune integral corectă sunt trei rezultate distincte.

| Ordine | Ce verificăm | Ce decidem din rezultat |
|---|---|---|
| Acum, fără antrenare | Test negativ cu două raportări, ultimul producător și dovada sa, continuări după Save/Open, cele 120 de alegeri după clarificare din panoul istoric. Comparăm starea proprie cu pornirea fiecărei ture din starea de referință. Măsurăm efectul local, cazurile nealiniabile, prima deteriorare, durata și revenirea, inclusiv contextul. | O greșeală anterioară poate strica mai multe ture. Verificăm separat ce se vede și ce se păstrează. O eventuală corecție a notei se aplică ambelor modele, cu ambele note publicate. |
| În paralel | Candidați înainte și după masca de tip, proveniență și compatibilitate. Rangul tuplei corecte între primele 1, 4 și 8 cu operație impusă și liberă. Cazuri cu două ținte, ancoră și inversarea capetelor. Coliziuni la intrări cu prefix identic, variație de nume, legături amestecate doar în proiecție, cauzalitate. | Ținte absente cer revizuirea contractelor sau a observațiilor. Ținte disponibile dar clasate slab motivează alegerea argumentelor pe rând. Dacă predomină efectele propagate, încercăm recuperarea din stări proprii. |
| La finalul rundei | Pe panoul de 240, pas, prefix corect, prima eroare și sesiune întreagă. Separăm suplimentele. Raportăm și trecerile nedominate pe desen și dialog. Păstrăm selecția pe dezvoltarea completă. | Nu folosim testul la alegere. Orice variantă nouă se încearcă separat. Pentru următoarea rundă discutăm alegerea după domeniul mai slab, cu departajare prin total. |
| După diagnostic | Perechi de dialog cu o singură schimbare relevantă sau irelevantă. Acoperire pe concepte cu și fără indicii. Adnotare oarbă stratificată pe sursă și validarea datelor. Curbă pe 10%, 30%, 60% și 100% cu buget constant doar dacă rezultatele justifică o nouă rundă. Separăm transferul pe cereri umane de șabloane. | Nu mărim volumul pentru a corecta un contract sau o etichetă greșită. |
| Dialog extins | Probe executabile înainte de orice tool nou. Clarificări întrerupte și simultane, mulțimi și numărare inclusiv zero, elipsă, sursa unei afirmații corectate, ordine variată și dialog fără desen. | Un meniu ulterior separat doar pentru ce nu se poate exprima sau păstra acum. Păstrăm cele 66 de operații pentru runda actuală. |

### Auditul răspunsului livrat și cele 240 de conversații

[Opt teste și reluarea a 41.208 decizii de dezvoltare](experiments/effect-audit/README.md) confirmă că evaluatorul inițial poate credita prima dovadă chiar dacă răspunsul final e altul. A doua verificare urmărește din ultimul mesaj apelul și dovada lui. Pe predicțiile publicate ambele dau aceleași verdicte pentru fiecare cerere. Dintre succese, 14 la fiecare model diferă la cel puțin un detaliu de continuare precum ultima mențiune. Nicio diferență de sursă sau de stivă Undo între succese. Păstrăm protocolul original de selecție.

În panoul mixt, după șase pași erau încă perfecte 18/240 sesiuni la toolVSS și 98/240 la wireVSS. Săgeata de la pasul 7 le pierde pe toate cele 18 și 93 din cele 98. Ștergerea de la pasul 8 pierde ultimele cinci. Numărate separat cu dovada cerută, întrebările de nume reușesc în 208/480, respectiv 338/480 cazuri. Așadar 0/240 sesiuni perfecte nu dovedește lipsa memoriei numelor.

### Sunt cerute decizii incompatibile pentru aceleași intrări?

[Audit complet pe antrenare și dezvoltare](experiments/observation-audit/README.md) cu 2.309.854 de decizii și 3.399.302 argumente. Toate țintele de referință erau admise de măștile de tip pe traseul corect. Am găsit patru grupuri cu intrare identică și ținte diferite, toate la antrenare. Trei schimbă doar replica socială. Într-unul „My name is Sam.” salvează numele, iar „My name is Sam!” doar salută, deși cititorul a produs aceeași intrare. Nicio observație inițială completă din cele 20.604 de dezvoltare nu se repetă exact în antrenare. După înlocuirea valorilor și păstrarea relațiilor de egalitate, 50,9% au o structură văzută. Aceasta nu măsoară sensul sau calitatea etichetelor fără duplicate.

### Ce permite executorul înainte de alegerea modelului

Am verificat [60 de programe impuse](experiments/dialogue-capabilities/README.md) pe 32 de texte, în memorie și după salvare și redeschidere. Cele opt refuzuri intenționate sunt reflectate în raport. Nicio schimbare la cele 66 de operații din rundă.

- Putem distinge două persoane cu același nume prin rol după întreruperea cu un edit. O clarificare și o întrebare de completare pot coexista.
- Două întrebări de completare se suprascriu. După întrebări despre nume sau oraș urmate de una despre vârstă, apoi „29”, starea este identică. Pentru „Paris.” continuările corecte pot fi diferite.
- Când valoarea lipsește, citirea ei pierde câmpul întrebării. După „Where does Ada live?” sau „How old is Ada?”, următorul „And Bea?” poate avea intrări identice pe fire și pe text, deși sunt cerute răspunsuri diferite. Cu un răspuns cunoscut, mențiunea reține câmpul.
- După corecție, căutarea inversă găsește mulțimea și numărul. Nicio operație nu primește mulțimea pentru a o comunica. Sursa afirmației corectate e în dovadă, dar nu se poate cere explicit printr-un apel de raportare a sursei.

Propun să păstrăm în starea SOP întrebări cu identitate și câmp, inclusiv cererile fără răspuns, apoi să adăugăm consumatorii de mulțimi și surse într-un meniu separat. Nu putem recupera din antrenare o diferență absentă din toate intrările.

## Înainte de antrenare

| Lucrare | Criteriu verificabil și stare |
|---|---|
| Ramuri | Am adus doar [controalele de test](experiments/references/) din `experiments/permuted-declarations`, commit `c4916cb0`. Cele două teste trec. Cele 50 de fișiere ale distribuției au aceleași amprente. Păstrăm toate trei ramurile. `second-opinion` rămâne arhivă, `language-recovery` așteaptă. |
| Selecție pentru demo | Comparăm cele șase variante publicate pe toate cele 20.604 cereri de dezvoltare. Cele 901 imposibile pentru meniul de 60 se numără ca ratări. Folosim greutățile existente. Din jurnale rezultă wireVSS cu 66 și indicii, 15.154 reușite, față de 14.602 cu 60. Verificăm amprentele, apelurile și exportul cu verdict în browser înainte și după publicare. |
| Suprapunere | Numărăm textele identice cu cele folosite efectiv la antrenare, cu majuscule și punctuație intacte, fără rândurile de context. Recalculăm efectul pe cereri văzute și nevăzute pentru toate șase. Raportăm recomandarea pentru o rundă viitoare. |
| Confirmare | Înghețăm înainte de antrenare un panou cu alte semințe și nume din aceleași generatoare, cu manifest, amprentă și reluare prin executor. Niciun model pe el până la confirmarea finală. Exporturile reale cu verdictul proprietarului au loc separat și nu intră în antrenare. |
| Copii retrase | Verificăm istoricul, arhivele și munca locală salvată pe DGX, inclusiv soplang-words-lib. Publicăm ce lipsește separat în arhivă. Pachetul SQLite rămâne identic. |
| Prima alegere greșită | Cu checkpointurile Python originale pe `typed`, reproducem numărătorile native, apoi numărăm o singură primă abatere pe cerere, după 0, 1, ≥2 apeluri încheiate și separat pe fiecare indice, STOP, operație și argument. Repetăm cu starea proprie, aliniată după sesiune și pas. Separăm desen, dialog, relații, pronume, persoană. La draw-pair.first verificăm masca și scorul alternativei. La frame-link.role și kind separăm disponibilitatea, indiciul și preferința. |
| Controlul adreselor | Deplasăm separat cu cinci locuri inaccesibile sfârșitul catalogului și începutul spațiului sesiunii. Păstrăm aceleași opțiuni și aceeași ordine. Verificăm caracteristicile, legăturile, țintele, măștile, scorurile și alegerile după revenirea la aceleași identități. Comparăm și perechi valide în care se schimbă ținta unui marcaj și recalculăm efectul corect. |

## Runda de antrenare prin pworker

1. **Control.** Ambele politici native de la zero, pe meniul `typed` cu 66 de operații. Cererea curentă și lumea publică sunt singurul context. Simulatorul și browserul execută aceleași tooluri JavaScript.
2. **Adresare separată.** Aceleași politici. Catalogul și firele locale au spații de adrese diferite. Pozițiile fizice pot varia. Legăturile SOP și argumentele reale se păstrează. Fără indicii despre sensul câmpurilor.
3. **Adresare separată și urmărirea referințelor.** Un pas în ambele sensuri pe rolurile declarate, înainte de rezumat și compararea candidaților, fără atenție suplimentară și fără numărul destinației în mesaj. Respectăm limitele fiecărui apel. Implementare și în browser. Amestecarea numelor la antrenare și alegerea succesivă a argumentelor rămân experimente ulterioare distincte.
4. **Comparabilitate.** Aceleași texte, stări inițiale, domenii de argumente, ponderări, ordine, seed 731, loturi de maximum 256, AdamW, încălzire 300 actualizări, maxime 0,0016 și 0,0008, pierderea nativă pe decizie. Program comun de rată pe mai multe treceri, fără repornirea optimizatorului. Salvăm greutăți, optimizator, pas, semnături și scor autonom la fiecare trecere. Oprire la prima trecere fără creștere pe dezvoltare, păstrăm maximul. Alegerea folosește exclusiv dezvoltarea completă. Directoare separate, plan și lansare prin pworker, verificare înainte de reluare.
5. **Verificări și raport.** Paritate Python–JavaScript inclusiv export, lipsa accesului la viitor, tranzacții respinse, Save/Open, controlul ambelor deplasări, redenumire, hobby și group cu și fără indicii, efect strict și după conținut, cu și fără catalog, erori inițiale, refuzuri, p50/p95 CPU. Comparații pereche pe sesiuni, intervale 95%, corecții și regresii cu exemple, comenzi și amprente. Repetăm pe alte semințe dacă apare un avantaj. Testele deja văzute sunt diagnostice. Păstrăm confirmarea separată de selecție.
6. **Memorie suplimentară, condiționată de diagnostic.** Un rezultat anterior poate influența direct doar alegerile ulterioare. Dacă există oportunitate, comparăm politica de bază cu un adaptor care vede ultimul rezultat. Acumularea între apeluri se justifică separat la cel puțin două rezultate precedente. Atunci testăm același adaptor cu stare păstrată, reset la fiecare cerere, poartă inițială zero, verificare cu reset pe aceleași greutăți. Recurența între straturi și recalcularea rămân în afara rundei de referințe. Nicio variantă experimentală în demo.
7. **toolLLM rămâne oprit.** La reluarea decisă de proprietar, alegem indiciile după wireVSS pe toată dezvoltarea. Verificăm întâi recuperarea pe o rulare scurtă, apoi integrăm ramura și stabilim frecvența salvărilor din costul măsurat al evaluării.

## Rezultate verificate înaintea noii antrenări

[Comenzile și metoda](experiments/references/) · [Fișierele de rezultate](experiments/references/results/) · [Demo](https://ml-circuits-research.github.io/nlu-demo/?mode=wireVSS)

| Dezvoltare cu starea proprie | toolVSS din 20.604 | wireVSS din 20.604 | toolVSS pe texte nevăzute | wireVSS pe texte nevăzute |
|---|---:|---:|---:|---:|
| 60 | 11.975 | 14.602 | 9.645 / 16.356 | 11.907 / 16.356 |
| 66 fără tip | 12.653 | 14.986 | 10.243 / 16.320 | 12.290 / 16.320 |
| 66 cu tip | 12.245 | 15.154 | 9.917 / 16.320 | 12.356 / 16.320 |

La 66 de operații, 4.284 cereri (20,79%) au textul identic în antrenare. Pe cele 15.609 formulări comune nevăzute, wireVSS cu 60 rezolvă 11.907, cel cu indicii 11.656. Suprapunerea literală nu explică singură inversarea ordinii pe test. Recomand dezvoltarea completă pentru alegere, cu textele nevăzute raportate distinct. Selecția rămâne aceeași și pe formulările nevăzute din întregul set. Demo-ul principal `7833cc31e2e567f5` servește toolVSS fără indicii și wireVSS cu indicii, ambele cu 66 de operații. Modelele sunt identice octet cu octet cu cele deja publicate. Commit demo `97fa2c0`, selecție `9bc6da39`.

Diagnosticul `gpu-92cf40357aef` a reprodus exact numărătorile native pe checkpointurile originale. Numărăm prima diferență de program pe cerere, dat fiind prefixul corect.

| Model | La primul apel | După unul | După două | După trei sau mai multe | Argument după un apel sau mai multe |
|---|---:|---:|---:|---:|---:|
| toolVSS | 5.075 | 152 | 145 | 0 | 269 |
| wireVSS | 3.054 | 76 | 8 | 0 | 79 |

Amânăm memoria suplimentară între apeluri. La ambele politici, primul nod corect era admis de masca de tip în toate cele 730 de alegeri draw-pair.first ajunse la acest argument. toolVSS a ales greșit în 506, wireVSS în 4. Media scorului corect minus cea mai bună alternativă a fost −0,23 respectiv +17,40. Cu 5 adrese suplimentare mascate la granița catalogului de 175, efectele corecte scad de la 12.245 la 8.952 și de la 15.154 la 11.530. În reprezentarea originală, pozițiile goale din cele două părți ale graniței produc aceeași deplasare fizică.

Cu starea proprie și arhivele browserului pe aceleași cereri, toolVSS a dat 5.727 de programe diferite dintre care 38 reușite strict, iar wireVSS 3.594 dintre care 16 reușite. Alte 2.670, respectiv 1.872 de cereri au eșuat cu programul corect și o stare deja diferită. Egalitatea replicii și păstrarea faptelor sunt cerințe distincte. Etichetele de catalog primesc o evaluare semantică separată, fără modificarea comparației înghețate.

Am înghețat și reluat toate cele 2.880 de cereri ale celor 240 de sesiuni noi fără a rula vreun model pe ele. [Date și loc pentru feedback real](https://github.com/ml-circuits-research/sop-llm-dataset/tree/0ba7de4d/dataset/assistant). [Auditul copiilor retrase](archive/retired-dgx/) este în `52907689`. Nicio modificare SQLite.

[Verificarea oarbă a 140 de predicții](experiments/references/labels/) a găsit 29 de răspunsuri plauzibile între 40 de ratări de catalog. La 19 dintre cele 40 de ratări ale dialogului structurat, răspunsul era plauzibil, dar starea finală diferea. Cele 24 de editări cu program diferit verificate au fost greșite. Eșantionul a fost stratificat intenționat. Nu extrapolăm aceste proporții la întreaga populație.

### Unde pierdem informație în dialog

[`python experiments/references/role_coverage.py`](experiments/references/results/role-coverage.json) numără termenii folosiți ca argument de rol, inclusiv în modulele suplimentare. Pe dezvoltare, cu modelele publicate `typed`, izolăm cererile obișnuite în care starea de plecare încă e corectă și primul apel cerut este `frame-link`. Fiecare model ajunge aici cu alt istoric.

| Efect corect pe întreaga cerere | Termen văzut ca rol la antrenare | Termen nou | Din cele noi, fără tip univoc în WordNet |
|---|---:|---:|---:|
| toolVSS | 1.314 / 1.326 | 176 / 790 | 108 / 716 |
| wireVSS | 1.438 / 1.449 | 202 / 832 | 177 / 760 |

În toate modulele de dezvoltare, `trainer` apare de 512 ori și `supervisor` de 500 de ori ca rol, fiecare de zero ori ca rol la antrenare. Ambele au sensuri diferite în WordNet. Proiecția existentă reține un tip numai când toate sensurile coincid. Proba evidențiază dependența de vocabular și distribuția dezechilibrată a exemplelor. Pentru a măsura efectul direct, este necesară o intervenție separată. Nu introducem acești termeni în antrenare pe baza erorilor din dezvoltare. În schimb toate cele 263 de tipuri de legătură structurală folosite în calculul mesajelor sunt prezente la antrenare.

[Întrebări în perechi](experiments/references/results/published-marker-pairs.json) din dezvoltare. Am înregistrat două proprietăți diferite ale aceluiași subiect, în ambele ordini, apoi am pus două întrebări pornind de la exact aceeași stare. Recalculăm ambele rezultate în executor. Cu marcajele de câmp publicate, wireVSS a reușit ambele întrebări în 84/84 de perechi ordonate, toolVSS în 39/84. Când am ascuns numai firele `frames.match`, rezultatele au fost 4/84 și 12/84. Sunt 14 întrebări distincte reutilizate, cu câmpuri cunoscute. Eliminarea firelor schimbă și lungimea intrării. Proba nu dovedește generalizare la un câmp nou.

## Rulări active

Codul de reprezentare este în `22b101ce`, iar antrenarea în `cd1560f2`. La proba `gpu-3be8a04ca7f6`, 42 de decizii pe fiecare din cele șase combinații au avut aceleași operații și alegeri permise la export. Diferența maximă pe scoruri a fost sub 0,000002. Prima probă eșuase înainte de calcul, la transferul tensorilor către exportul CPU. Runda de control `gpu-23691994ac2f` pornește de la zero. În aceeași coadă exclusivă, `gpu-b23106a51b53` separă adresele și `gpu-49373a3c3132` propagă informația între fire. Comparăm după efectul autonom strict cu etichetele de la începutul rundei.

### Control de la zero · selecție încheiată

Au rulat șase treceri fără repornirea optimizatorului. La ambele modele numărul de reușite a scăzut la a șasea trecere. Păstrăm trecerea 5 și toate salvările. Pe fiecare trecere au fost 904.035 prezentări ponderate, din 871.051 cereri de antrenare. Cele 901 de cereri suplimentare de dezvoltare intră în selecție alături de desen și dialog.

| Model | Reușite din 20.604 pe fiecare trecere | Desen la trecerea 5 | Dialog la trecerea 5 | Suplimente |
|---|---|---:|---:|---:|
| toolVSS | 9.435, 11.318, 11.903, 12.105, 12.430, 12.270 | 7.458/11.506 (64,8%) | 4.320/8.197 (52,7%) | 652/901 |
| wireVSS | 13.341, 14.560, 14.714, 14.751, 15.240, 14.677 | 9.508/11.506 (82,6%) | 4.865/8.197 (59,4%) | 867/901 |

### Separarea adreselor · verificată

[Rezultate pe treceri și comparații pereche](experiments/references/results/round/) la `cf319e57`. Comanda pentru fiecare variantă este `python experiments/references/final.py NUME test rename catalog session`. Același meniu de 66, aceeași ordine de prezentare, sămânța 731. Modelele cu adrese separate păstrează toate alegerile când deplasăm cu cinci poziții catalogul sau sesiunea. La redenumire sensibilitatea rămâne. La `field.hobby` toate cele patru variante au 0/396, iar pe conversațiile integrale 0/240.

| Model | Control, test din 28.972 | Adrese separate, test din 28.972 | Desen din 14.959, separat | Dialog din 14.013, separat | Dezvoltare la fiecare trecere, separat, din 20.604 |
|---|---:|---:|---:|---:|---|
| toolVSS | 13.713 (47,3%) | 14.067 (48,6%) | 8.461 | 5.606 | 9.676, 10.610, 11.148, 11.674, **11.972**, 11.899 |
| wireVSS | 16.834 (58,1%) | 17.797 (61,4%) | 10.761 | 7.036 | 13.203, 14.415, 14.821, 15.259, 15.264, **15.711**, 15.068 |

Pentru wireVSS, câștigul la dialog este de 7,16 puncte față de controlul reantrenat, interval 95% între 6,02 și 8,28 la reeșantionarea sesiunilor. La desen sunt −0,27 puncte, interval între −1,24 și +0,73. Rezultatul total rămâne sub cel al modelului publicat (18.368/28.972). Nicio schimbare de model local în demo.

Varianta care propagă conținutul între fire rulează prin pworker în `gpu-19c9189ed74a`. O eroare în contorizarea loturilor cu legături a oprit prima încercare înainte de o trecere completă. Corecția `52f130c7` numără cererile după rânduri. Controalele de rang și de destinații permutate din `dbb00bae` se rulează după selecția tuturor celor șase modele.

### Recalcularea în wireVSS publicat

Pe toate cele 20.604 cereri de dezvoltare, repetarea calculului cu amestec zero a reprodus fiecare decizie. Cu 0,02, am câștigat 14 și am pierdut 10, adică +0,019 puncte procentuale. Cu 0,05, am câștigat 28 și am pierdut 12, adică +0,078 puncte. Intervalele de 95% pe sesiuni sunt [−0,049, +0,078] și [−0,015, +0,190]. Ambele includ zero. Nu introducem această recalculare în produs. Nu am măsurat aici o recurență antrenată. [Comenzi](experiments/references/README.md#frozen-weights-and-final-measurements) și [raport](experiments/references/results/recirculation.json).

### Versiunea publică pentru comparații

[Demo](https://ml-circuits-research.github.io/nlu-demo/) și [comparație](https://ml-circuits-research.github.io/nlu-demo/model-comparison/) la `1cfd82e` cu apiLLM opțional. În Settings → API settings se pot alege cele șase modele externe sau un ID personalizat. Am verificat nouă fișiere servite efectiv de GitHub Pages, 50 de active locale cu aceleași amprente și ambele interfețe în Chromium cu răspunsuri simulate. Cheia proprie rămâne în localStorage, accesibilă scripturilor de pe aceeași origine. Apelurile reale de măsurare trec prin pworker. [Instalare și limite](experiments/api-ui/README.md). Meniul implicit local și modelele publicate sunt neschimbate.

## Rezultatele de pornire și infrastructura (istoric)

**Decizie.** Reantrenăm împreună toolVSS și wireVSS la fiecare rundă de modele mici, pe aceleași date verificate. Păstrăm alegerea individuală în demo. Combinarea testată rămâne în afara demo-ului. toolLLM este oprit la cererea proprietarului. Până la oprirea mașinii, jurnalul ajunsese la 600 de actualizări, fără o salvare reluabilă. Am reconstruit intrările meniului ales din datele publice și am verificat amprentele ambelor fișiere și ale meniului. [Modificarea de recuperare](https://github.com/ml-circuits-research/sop-wireVM/commit/28755e21) rămâne separată și neverificată în antrenare.

## Unde greșește fiecare

[Demo](https://ml-circuits-research.github.io/nlu-demo/) · [Toate cele șase variante](https://ml-circuits-research.github.io/nlu-demo/model-comparison/) · [Rezultate pe operații](experiments/compare/results/continued/)

Pe cele 28.972 de cereri de test, modelul rulează apelurile și păstrează starea produsă de ele. Grupăm după programul de referință, inclusiv când modelul alege domeniul greșit. Măsurăm efectul strict al cererii întregi. O greșeală veche poate strica și un răspuns ulterior. Proba nu măsoară naturalețea conversației. Niciunul dintre cele șase modele nu a dus la capăt fără eroare vreunul dintre cele 240 de dialoguri mixte de câte 12 pași.

| Meniu | toolVSS desen din 14.959 | wireVSS desen | toolVSS dialog din 14.013 | wireVSS dialog |
|---|---:|---:|---:|---:|
| 60 operații | 55,65% | 73,97% | 36,41% | 40,78% |
| 66 fără indicii despre tipul valorii | 56,45% | 76,13% | 37,07% | 46,28% |
| 66 cu indicii | 54,72% | 75,47% | 36,94% | 50,52% |

Cu 66 fără indicii, cererile care încep cu adăugarea unui nod reușesc în 87,70% la toolVSS și 98,05% la wireVSS (1.130 cereri). Cele care încep prin alegerea a două noduri ajung la 6,26% și 98,15% (703), iar poziționarea relativă la 27,27% și 97,42% (660). Sunt categorii după primul apel de referință. Ca să localizăm eroarea în alegerea argumentelor trebuie verificată și prima decizie greșită, pornind de la aceeași stare corectă.

Reproducere cu obiectele publicate, după pregătirea din [ghid](experiments/compare/README.md) și `package_selected.py`.

```sh
DR="$DR/compare/continued/verification" python experiments/compare/domains.py {baseline,plain,typed}-{toolVSS,wireVSS}
```

## Poate toolVSS să ofere o a doua opinie?

[Cod, comenzi și rezultate](https://github.com/ml-circuits-research/sop-wireVM/tree/2e98459f/experiments/compare/results/opinion). Am folosit variantele publicate cu 66 de operații și indicii. Ambele propun un program pe aceeași stare. La primul dezacord, diferența dintre primele două scoruri pentru operație sau argument decide dacă preluăm programul toolVSS. Regula s-a fixat pe 20.604 cereri de dezvoltare. La test, combinația și wireVSS singur au evoluat în sesiuni independente.

| Test | wireVSS | Împreună | Corectate | Stricate | Diferență în puncte, interval 95% pe sesiuni |
|---|---:|---:|---:|---:|---|
| Desen | 11.289 | 11.243 | 414 | 460 | −0,31 [−0,80, +0,18] |
| Dialog | 7.079 | 6.928 | 155 | 306 | −1,08 [−1,57, −0,59] |
| Total | 18.368 (63,40%) | 18.171 (62,72%) | 569 | 766 | −0,68 [−1,10, −0,26] |

Pe aceeași stare a combinației, toolVSS a avut singur soluția în 654 de cazuri, iar wireVSS în 3.877. Aceste cifre descriu oportunități la pasul curent. Tabelul include și consecințele schimbărilor anterioare. Pe cele 1.392 de cereri suplimentare, diferența a fost de +0,43 puncte [−0,07, +1,04]. Nu avem un câștig demonstrat. Proba a calculat ambele programe integral, deci nu estimează costul unei implementări selective.

## Ce am aflat despre identificatori

[Cod, comenzi și rezultate](https://github.com/ml-circuits-research/sop-wireVM/tree/a98220af/experiments/compare/results/permuted). Am folosit aceleași trei treceri ca variantele de control cu indicii, cu 904.035 prezentări ponderate pe trecere. Am ascuns declarațiile rezervate la antrenare și am permutat pe sesiune identificatorii și numele din intrarea modelelor. Executorul păstrează catalogul real. Ambele variante experimentale au fost alese la trecerea 3.

| Model | Test obișnuit | Același test, doar numele interne schimbate |
|---|---:|---:|
| toolVSS publicat | 46,12% | 28,31% |
| toolVSS experimental | 19,55% | 23,99% |
| wireVSS publicat | 63,40% | 36,46% |
| wireVSS experimental | 29,06% | 37,22% |

Pe testul obișnuit, ambele experimente au rezolvat 0/396 pentru hobby, deși proprietatea era indicată de fiecare dată, în 280 de cazuri singură dacă includem și indiciile de tip. Pentru group, 0/204 aveau marcaj și niciunul dintre modele nu a cerut clarificare. Nu există exemple în celelalte două combinații de concept și prezență a indiciului. Întrebările se numără după starea raportată de tool, fără o evaluare a relevanței.

**Limită măsurată.** Cele cinci declarații reintroduse la test schimbă și adresele tuturor firelor sesiunii. Pe 20.604 cereri de dezvoltare am păstrat greutățile și exact aceleași 170 de opțiuni, apoi am rezervat cinci poziții inaccesibile la capătul catalogului. Doar adresele dinamice și referințele către ele se schimbă. toolVSS scade de la 46,58% la 34,60%, wireVSS de la 66,44% la 51,32%. Encoderul reprezintă legătura prin numărul țintei. Experimentul combinat nu izolează efectul permutării.

## Antrenarea prin pworker

Am trecut lansarea perechii toolVSS și wireVSS prin [pworker](https://github.com/AssistOS-AI/Ploinky-Worker/blob/d3ded20/docs/training.md). [Procedura](experiments/compare/README.md#training-through-pworker) cere acces exclusiv la GPU, verifică resursele, urmărește progresul și validează fișierele produse. Recomandarea este în `AGENTS.md` din ambele depozite de antrenare, inclusiv [soplang-nlu](https://github.com/ml-circuits-research/soplang-nlu/blob/3ff239f/AGENTS.md).

Pe codul `36b2bcfb`, [proba gpu-9aa2c66cc041](experiments/compare/results/continued/worker-probe.json) a trecut același lot real de 256 de cereri prin ambele arhitecturi inițializate de la zero. Am verificat protecțiile procesului, ieșirea cu cod 0 și amprente identice ale greutăților înainte și după. Au fost zero actualizări. Pentru celelalte etape am verificat comenzile și validarea artefactelor existente. Cele șase modele publicate au fost antrenate înainte de integrarea pworker.

```sh
bash experiments/compare/queue.sh plan probe
bash experiments/compare/queue.sh submit probe
```

Jurnalul disponibil nu stabilește cauza blocării mașinii. Am refăcut pe disc ambele intrări temporare pentru `plain` și am verificat amprentele originale. Înainte de o rundă pe toate meniurile trebuie refăcute pe disc și intrările temporare pentru `baseline` și `typed` cu `prepare.py`. Greutățile publicate și rezultatele verificărilor sunt intacte.

## Propunerea inițială, înlocuită de planul activ de mai sus

1. Separăm în encoder adresele catalogului de cele ale firelor sesiunii. Legăturile SOP și argumentele executorului rămân intacte. Înainte de antrenare verificăm automat că adăugarea unor poziții inaccesibile nu modifică observațiile, referințele sau țintele existente. Verificăm aceeași reprezentare în simulator și în browser.
2. Reantrenăm ambele modele prin pworker pe aceleași sesiuni și în aceeași ordine. Comparăm cu același meniu cu indicii, schimbând numai adresarea. Alegem pe dezvoltare după efecte autonome și păstrăm ultima îmbunătățire. Nu modificăm simultan datele, ponderile sau vocabularul.
3. Repetăm controlul de adresare, testul obișnuit separat pe desen și dialog, cele 240 de dialoguri, conceptele rezervate și redenumirea. Raportăm și prima eroare la cele două referințe de desen, cu starea corectă și cu starea proprie. Dacă adresarea stabilă elimină sensibilitatea dar rămân confuziile, următoarea întrebare este dacă modelele folosesc efectiv legătura dintre marcaj și declarația indicată. Verificăm asta separat înainte să schimbăm datele sau arhitectura.
4. Nu publicăm variantele experimentale în demo. Un eventual selector nou trebuie validat pe sesiuni întregi. Setul actual a fost deja consultat, deci confirmarea unei îmbunătățiri va necesita și cereri independente de generatoare.

## Istoricul rundei din 17 decembrie 2026

* Fiecare dintre cele șase rulări continuă din greutățile de la trecerea 3. Starea AdamW nu fusese salvată. O reinițializez o singură dată și păstrez rata finală a programului inițial (12% din rata de vârf, 0,000192 pentru toolVSS și 0,000096 pentru wireVSS). Acest nivel e comun finalului rulării și continuării, fără a ghici câte treceri urmează. Păstrez pentru fiecare trecere greutățile, starea optimizatorului și scorul. Datele, ordinea determinată de numărul trecerii, limitele și executorul rămân aceleași.
* La prima egalitate sau scădere a numărului de cereri rezolvate autonom pe dezvoltare opresc varianta și păstrez trecerea anterioară. Între meniuri aleg pentru fiecare model pe cele 19.703 cereri comune de dezvoltare. La egalitate prefer meniul de 60, apoi 66 fără tip. Pentru toolLLM aleg între cele două meniuri de 66 după suma rezultatelor celor două modele pe toate cele 20.604 cereri de dezvoltare, cu preferință pentru cel fără tip la egalitate.
* Când trec verificările, demo-ul principal primește cele două modele selectate. Ascund toolLLM vechi până la publicarea celui nou. Experimentul de redenumire a conceptelor rămâne separat.

## Rezultate pe dezvoltare cu apeluri autonome

Pe cele 19.703 cereri comune aleg toolVSS cu 66 de operații fără indicii (12.098 rezolvate, trecerea 5) și wireVSS cu 60 (14.602, trecerea 3). Doar meniurile de 66 au acces la bibliotecă. Pentru toolLLM folosesc meniul fără indicii, care a strâns 27.639 reușite față de 27.399 cumulat pe cele două modele. Variantele cu 66 au în curba lor încă 901 cereri de identitate și bibliotecă.

| Model | Operații | Cereri | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Păstrată |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| toolVSS | 60 | 19703 | 48,96% | 55,89% | 59,36% | 60,78% | 60,20% | — | — | 4 |
| toolVSS | 66 fără tip | 20604 | 48,39% | 55,52% | 58,79% | 58,86% | 61,41% | 61,11% | — | 5 |
| toolVSS | 66 cu tip | 20604 | 48,24% | 55,64% | 59,43% | 59,31% | — | — | — | 3 |
| wireVSS | 60 | 19703 | 65,93% | 72,70% | 74,11% | 63,07% | — | — | — | 3 |
| wireVSS | 66 fără tip | 20604 | 65,42% | 70,09% | 71,99% | 72,09% | 72,61% | 72,73% | 71,51% | 6 |
| wireVSS | 66 cu tip | 20604 | 66,99% | 71,41% | 73,55% | 72,20% | — | — | — | 3 |

Comenzile sunt `python experiments/compare/extend.py` și `python experiments/compare/package_selected.py`. [Scorurile pe treceri, selecția și probele locale în Chromium](experiments/compare/results/continued/) includ amprentele greutăților de browser. Scăderea la prima trecere după reinițializarea optimizatorului, mai ales la wireVSS cu 60 de operații, nu stabilește limita de capacitate a modelului.

## Testul celor șase modele publicate pe 17 decembrie

Pe 28.972 de cereri comune, fiecare model a lucrat cu efectele propriilor apeluri. Tabelul arată procentele de efecte corecte, strict și după conținut. Coloana fără catalog exclude 2.030 de replici sociale. Cele 1.392 de cereri suplimentare de identitate și bibliotecă sunt accesibile doar meniului de 66. Am păstrat selecția făcută pe dezvoltare. Panourile au mai fost folosite la raportare.

| Model | Meniu | Strict | Conținut | Fără catalog | Supliment | hobby din 396 | group din 204 | Dialoguri complete din 240 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| toolVSS | 60 | 46,34% | 46,34% | 45,17% | — | 0 | 2 | 0 |
| toolVSS | 66 fără tip | 47,08% | 47,08% | 45,95% | 89,66% | 0 | 0 | 0 |
| toolVSS | 66 cu tip | 46,12% | 46,12% | 44,96% | 75,29% | 0 | 2 | 0 |
| wireVSS | 60 | 57,92% | 57,92% | 57,31% | — | 0 | 1 | 0 |
| wireVSS | 66 fără tip | 61,69% | 61,69% | 61,51% | 98,64% | 0 | 1 | 0 |
| wireVSS | 66 cu tip | 63,40% | 63,40% | 63,24% | 97,92% | 0 | 0 | 0 |

Niciun model nu a executat corect toți cei 12 pași ai vreunuia dintre cele 240 de dialoguri mixte. O eroare de stare poate compromite toți pașii care urmează. Procentul pe cereri individuale nu estimează rata de succes a unei conversații complete.

[Editorul](https://ml-circuits-research.github.io/nlu-demo/) folosește toolVSS cu 66 fără tip și wireVSS cu 60. [Comparația](https://ml-circuits-research.github.io/nlu-demo/model-comparison/) conține toate șase. toolLLM vechi este ascuns. Versiunea Git a site-ului este [editor-2026-12-17](https://github.com/ml-circuits-research/nlu-demo/tree/editor-2026-12-17). Pentru verificarea variantei selectate se folosește comanda de mai jos, cu numele complet al arhivei fără extensie.

`DR="$DR/compare/continued/verification" python experiments/compare/evaluate.py plain-toolVSS 4`

## Salvări toolLLM (rulare întreruptă, în pauză)

Rularea lungă folosește meniul de 66 fără tip, cu prioritate pentru experimentul separat pe modelele mici. Comanda de pornire sau reluare este `python experiments/compare/language.py`. Din 14.126 de actualizări pe trecere (904.035 prezentări), salvez la pașii 3.532, 7.063, 10.594 și 14.126. La viteza anterioară înseamnă circa 6,5 ore între două evaluări. Evaluarea folosește toate cele 20.604 cereri de dezvoltare, cu apeluri proprii, efect strict, 16 sesiuni paralele și exportul Q5 efectiv. Se păstrează maximul anterior la prima stagnare sau scădere. Rata rămâne la 15% din vârf după prima trecere.

Proba de infrastructură a folosit un singur lot real separat. Am verificat revenirea la parametri, optimizator și generatoarele aleatoare CPU și CUDA, exportul Q5 și o sesiune prin serverul local. Proba nu produce un scor de calitate. Versiunea publică rămâne cea cu șase modele mici.

## Runda inițială de trei treceri

[Pagina separată de test](https://ml-circuits-research.github.io/nlu-demo/model-comparison/) oferă cele șase modele pe fire. Am verificat în Chromium [comutarea, răspunsurile și exportul cu verdict](experiments/compare/results/six-hosted.json). În Save chat rămân și replicile modelelor schimbate între timp. Pagina principală de chat nu s-a schimbat. Prima rulare toolLLM nu avea salvări intermediare și a fost oprită la cererea proprietarului.

## Testul cu apeluri executate de modele

Pe 28.972 de cereri comune, wireVSS cu informații despre tip rezolvă 18.368. Cu meniul de 60 rezolvă 16.780. Avantajul pe cereri individuale nu se extinde la dialogurile complete. Niciuna dintre cele șase variante nu trece toți pașii în vreunul dintre cele 240 de dialoguri mixte de 12 pași. Niciuna nu reușește pe cele 396 de cereri cu proprietatea rezervată `hobby`. Categoria rezervată `group` apare în ultima coloană. Pentru modelele pe fire, nota strictă și cea după conținut coincid la nivelul totalurilor raportate.

| Model | Operații | Strict | Conținut | Fără catalog | Doar catalog | Supliment | Grup |
|---|---|---:|---:|---:|---:|---:|---:|
| toolVSS | 60 | 45,9% | 45,9% | 44,7% | 62,7% | — | 1/204 |
| toolVSS | 66 fără tip | 46,7% | 46,7% | 45,6% | 61,1% | 87,9% | 0/204 |
| toolVSS | 66 cu tip | 46,1% | 46,1% | 45,0% | 61,5% | 75,3% | 2/204 |
| wireVSS | 60 | 57,9% | 57,9% | 57,3% | 66,0% | — | 1/204 |
| wireVSS | 66 fără tip | 61,0% | 61,0% | 60,7% | 64,7% | 99,3% | 1/204 |
| wireVSS | 66 cu tip | 63,4% | 63,4% | 63,2% | 65,6% | 97,9% | 0/204 |

Fără catalog sunt 26.942 de cereri, iar catalogul are 2.030. Suplimentul de identitate și cunoaștere are 1.392 de cereri separate. [Fișierele de rezultate](experiments/compare/results/) conțin numărătorii și ambele note pentru fiecare categorie. În cele 20.604 cereri de dezvoltare cu tipuri, prima greșeală la [wireVSS](experiments/compare/results/typed-wireVSS-first-error.json) este un argument în 3.066 din 3.138 de ratări. Primele trei sunt categoria entității (815), grupul replicii (743) și obiectul modificat (391). La [toolVSS](experiments/compare/results/typed-toolVSS-first-error.json), 5.248 din 5.372 de ratări încep cu un argument greșit, cel mai des rolul entității (1.044). Aceste diagnostice folosesc prefixele corecte.

## Cum am făcut selecția

* La cererea proprietarului am schimbat selecția pe 17 decembrie, după ce au fost calculate [primele rezultate pe test](experiments/compare/results/loss-selection/) pentru variantele cu tipuri. Testul a fost deci văzut. Rezultatele acelea rămân istorice. Alegerea nouă folosește numai dezvoltarea, fără sesiuni cu concepte rezervate. Reiau antrenările mici cu aceleași date, ordine, inițializare și trei treceri. Salvez toate trecerile. Aleg cea cu cele mai multe cereri rezolvate prin execuție autonomă pe dezvoltare, cu greutățile de browser. La egalitate aleg prima. Pentru toolLLM aleg dintre cele două meniuri noi după media proporțiilor rezolvate de toolVSS și wireVSS pe dezvoltare. La egalitate aleg meniul fără observații. toolLLM are o singură trecere.
* Rezultatul principal este efectul pe test pornind de la starea proprie după fiecare pas, cu și fără cererile rezolvate exclusiv prin catalog. Catalogul definește o singură alegere pe grup de intenție. Orice replică din grup este acceptată. Programele exacte cu pașii anteriori furnizați corect sunt diagnostice pe dezvoltare. La [control](experiments/compare/results/scorer-control.json), evaluatorul a acceptat toate cele 28.972 de programe comune traduse și toate cele 1.392 suplimentare.
* Rezerv dinainte proprietatea `field.hobby` și categoria `kind.group`. Exclud din antrenare și selecție întreaga sesiune dacă programul folosește unul dintre aceste argumente, inclusiv în pași de context. Declarațiile rămân accesibile. Testul obișnuit include toate cererile eligibile. Separat raportez cererile care solicită direct conceptele rezervate.
* Pentru meniul nou, [cele patru module](https://github.com/ml-circuits-research/sop-llm-dataset/tree/751f0205/dataset/assistant/editor-capabilities-v1) includ și introducerea implicită a unei persoane și întrebări personale și generale cu același verb. Meniul de 60 nu poate exprima toate aceste operații. Îl măsor pe partea comună. Ponderea unui modul este raportul dintre numărul de cereri de dezvoltare și de antrenare din acel modul, împărțit la raportul corespunzător pentru datele comune. Astfel, proporțiile de antrenare reproduc amestecul de la dezvoltare. Este o alegere de distribuție, fără căutare de ponderi pe test.
* Fereastra toolLLM are 4.096 de tokeni, cu 384 rezervați programului. Programul este scris într-o singură etapă. Pentru măsurarea separată a timpului în browser folosesc și intrarea cu rezultatele executorului. Aceste rezultate ulterioare nu intră în predicția evaluată.

**Date pregătite.** Meniul vechi primește 864.502 exemple. Cele noi au fiecare 871.051 exemple înaintea ponderării. Am rezervat 31.387 de cereri din antrenare și 827 din dezvoltare odată cu sesiunile lor. Ponderile calculate pe dezvoltare sunt 7,31 pentru cele două module de identitate, 4,56 pentru cunoaștere și 4,79 pentru perechile cu același verb. Rezultă 904.035 prezentări pe trecere. Ambele variante de 66 au aceeași amprentă a țintelor. [Rezultatele verificărilor](experiments/compare/results/) includ și amprentele greutăților neschimbate pentru loturile de control.

**Selecția pentru toolLLM.** Pe 20.604 cereri de dezvoltare executate autonom, a câștigat a treia trecere pentru ambele modele cu ambele meniuri de 66. Cu indicii de tip, toolVSS rezolvă 12.245 și wireVSS 15.154. Fără ele rezolvă 12.113 și 14.832. [Media](experiments/compare/results/choice.json) este 66,49% față de 65,39%. Prin urmare toolLLM primește observațiile despre tipul valorii. Diferența mică provine dintr-o singură inițializare pentru fiecare model.

**Citirea rezultatelor.** La test, aceeași execuție primește două note. Cea strictă păstrează identificatorii și verifică dovezile fiecărui fapt. Nota după conținut permite renumerotarea persoanelor numai cu o corespondență unu la unu care conservă rolurile, numele, faptele și referințele active. În bibliotecă păstrează subiectul, câmpul, direcția, valorile și perechile valoare–sursă cerute. Acceptă surse verificate în plus pentru exact aceleași valori. Nu relaxează criteriul pentru desen. Cele 240 de conversații au deja condiții pe efect și pe numele reamintite. Folosesc aceeași notă la ambele coloane. Etichetele celor 42 de grupe de catalog (197 de formulări) rămân neschimbate, inclusiv cazurile semnalate ca zgomotoase.

**Acoperire pentru runda următoare.** În setul folosit efectiv, `frame-inverse` și `frame-related` au zero exemple. `draw-find` are 15.618 apeluri de antrenare (7.334 din `interruptions`, 4.333 din `original`, 3.951 din `varied`) și zero pe dezvoltare sau test. Nu putem afirma că aceste trei operații sunt învățate. Datele pentru ele rămân pentru runda următoare.

## Istoric înainte de antrenare · runda a doua

**Pentru review.** Am verificat meniul candidat de 66 de operații, inclusiv identitatea, interogarea bibliotecii și indiciile din valori. Acest raport precedă acordul pentru antrenările de mai sus.

Indiciile despre valori aduc mai des câmpul corect printre variante (81,47% → 91,69% pe test), dar lasă mai rar doar câmpurile corecte (63,83% → 61,02% pe replici cu câmpuri explicite). De aceea le-aș păstra ca informații cu sursă, fără să impun selecția. Niciuna dintre cifre nu reprezintă precizia unui asistent antrenat.

[Codul meniului](experiments/schema_tools/combined.mjs) · [Rezultatul complet](experiments/schema_tools/markers.json) · [Datele noi și manifestele](https://github.com/ml-circuits-research/sop-llm-dataset/tree/c10f0b77/dataset/assistant/editor-capabilities-v1) · [Reproducere](tools/capabilities/README.md)

Cele două module noi conțin 7.051 de cereri controlate și sunt separate de corpusul inițial. Înainte de lansarea unui antrenament, alegem explicit meniul, ponderile acestor module și comparația cu sau fără observații. Comanda veche de antrenare nu selectează automat acest candidat.

## 1. Apeluri cu număr de argumente dat de contract

Am ales lățimea maximă din meniul compilat și ordinea declarată în fiecare contract. Astfel, adăugarea unui argument nu cere o nouă constantă în cele trei modele. Exporturile includ contractele. La încărcare se verifică forma, iar țintele cu rol ori referință imposibilă sunt respinse.

| Meniu | Pași recitiți | Apeluri cu 4 argumente | Poziții maxime | Tokeni maximi intrare / țintă |
|---|---:|---:|---:|---:|
| Actual, 60 operații | 985.816 | 0 | 161 | 1.093 / 75 |
| Tradus, 62 operații | 985.816 | 382.806 | 165 | 1.582 / 75 |
| Candidat final, 66 operații | 985.816 | 382.806 | 166 | 1.657 / 75 |

Același corpus de fiecare dată. O poziție poate fi și locul unde modelul alege următorul apel. Sunt 895.889 antrenare, 20.530 dezvoltare, 28.972 test și 40.425 pași de context. Am verificat argumentele și disponibilitatea referințelor pas cu pas pentru reprezentarea comună toolVSS și wireVSS, plus tokenizarea programelor pentru toolLLM. [Rezultate](tools/contract-check/targets.json) prin `python experiments/schema_tools/run.py --targets --workers 18 --out /tmp/targets.json`. Amprenta traducerii a rămas identică.

[În Chromium](tools/contract-check/browser.json), toate trei au emis `tool.frame-set` cu subject, field, act și value. `python tools/contract-check/run.py /tmp/browser.json` exportă temporar două rețele neantrenate cu operația impusă și reambalează greutățile FunctionGemma existente pentru o gramatică restrânsă la exemplu. E un test de formă. Nu măsoară calitatea alegerii.

**Ce reprezintă volumul.** Un program aici este secvența furnizată pentru o singură cerere. [Numărătoarea](tools/contract-check/diversity.jsonl) cu `python tools/contract-check/diversity.py` pe meniul inițial dă la antrenare 513.088 sesiuni, 410.402 cu un singur pas. Cele 895.889 de cereri supravegheate au 466.629 texte distincte literal, 86.015 ținte distincte incluzând argumentele și doar 84 de succesiuni de nume de operații. În 155.163 de cazuri ținta este doar dialog-reply. Acest volum nu măsoară varietatea semantică.

## 2. Decizie pentru identitate, înainte de generarea datelor

Un identificator aparține persoanei. Rolurile sunt legături cu altă persoană. Păstrăm cheia persoanei existente când este indicată fără ambiguitate, în loc să copiem proprietățile într-o nouă fișă pentru fiecare rol. Modelul alege operația, iar executorul verifică referințele.

* „My friend Ion is also my colleague.” Dacă există o singură potrivire pentru Ion, păstrăm identificatorul și adăugăm relația cu aceeași persoană.
* „Another friend of mine is Mara.” Cererea explicită de persoană nouă produce un identificator separat, chiar dacă relația există deja.
* „Where does my friend live?” Cu doi prieteni posibili cerem clarificare. „No, another friend, not Ion.” poate selecta doar o alternativă unică dintre cele deja oferite. Cu mai multe rămâne o întrebare deschisă. Excluderea nu șterge faptele lui Ion.
* Un nume singur nu dovedește că două persoane sunt aceeași. Testele cer păstrarea legăturilor după salvare și reîncărcare.

### Ce a trecut la identitate

Meniul candidat adaugă `identity-also` și `identity-except`. Al doilea rol este o legătură `frames.role` cu subiect, părinte, sursă și moment. Rămâne în circuit după reîncărcare. Alegerea unei noi identități folosește `fresh.person`. Excluderea lucrează numai pe persoane deja propuse într-o clarificare. Testele negative includ omonime, rol inventat, rol duplicat și excludere fără clarificare.

[312 sesiuni de 13 cereri](tools/capabilities/identity.json), toate reexecutate, cu reîncărcare la fiecare pas. Sunt 4.056 de rânduri, 312 alegeri explicite de persoană nouă, 312 roluri suplimentare, 936 clarificări, 624 excluderi în ambele direcții. Exemplu cu Ion în Oslo și Mara în Londra. Întrebarea despre prieten cere clarificare, excluderea lui Ion produce „London.”, iar întrebarea despre coleg produce „Ion.”. Maxim 47 poziții, 1.042 tokeni de intrare cu meniul complet și 59 de ieșire. [Rețeta](tools/capabilities/) și [datele de verificare](https://github.com/ml-circuits-research/sop-llm-dataset/tree/dccf6ea4/dataset/assistant/editor-capabilities-v1) folosesc nume separate pe partiții. Același scenariu repetat nu dovedește generalizare. `npm test` trece cu 36 de teste, plus 17 teste Python ale editorului.

## 3. Citirea bibliotecii

[Codul de căutare](browser/knowledge-context.mjs) folosește o sursă tipizată pe apel. Am ales apeluri repetabile în locul unei liste variabile în argument. [Adaptorul](browser/library-acts.mjs) aplică operații de citire, invers și relație pe o proiecție cu sursă. Funcționează în meniul candidat de 66 operații. Aceleași tipuri de operații au contracte separate pentru afirmațiile persoanei și pentru dovezile externe, astfel încât un rezultat extern să nu poată fi folosit drept afirmație personală. Sunt declarate [nouă câmpuri](worlds/knowledge/access.sop). Extinderea la alte câmpuri necesită declarații. Restul bibliotecii rămâne accesibil în instantaneele native.

```sop
@t1 tool.knowledge-find query=$literal.cats source=$knowledge.general
@t2 tool.knowledge-get batch=$batch.t1 field=$kb.legs direction=$direction.value
```

„How many legs do cats have?” găsește cat prin lema soplang-nlu și întoarce „4 [hand-core 1]”. Sursa, identificatorul și statutul de fragment rămân pe firul de dovadă. Citațiile păstrează calea, licența și amprenta. Pentru fiecare răspuns am verificat prezența faptului așteptat și a sursei. Nu am verificat exhaustiv fiecare valoare suplimentară din fiecare sursă.

În prima rulare 37 de eșecuri din 2.995. O mențiune secundară putea bloca lema sau umple rezultatele înainte să apară subiectul. Indexul prioritizează acum cheia subiectului declarat și apoi valorile relațiilor căutabile invers. Am păstrat forma literală la egalitate, apoi lemele și aliasurile declarate neambiguu prin core.word. Generatorul suprascria unele plurale cu sinonime din alte fișiere, de exemplu hens cu chicken. Am păstrat prima formă declarată și am refăcut lotul. [Date](https://github.com/ml-circuits-research/sop-llm-dataset/tree/0582c00a/dataset/assistant/editor-capabilities-v1), [comenzi](tools/capabilities/), [cifre](tools/capabilities/knowledge.json).

| Verificare controlată | Rezultat |
|---|---:|
| Dovadă și sursă găsite, cu apelurile date | 2.140 / 2.140 |
| Citire valoare, relație directă, inversă | 1.578 / 421 / 141 |
| Formă literală, lemă, alias declarat | 1.908 / 220 / 12 |
| Câmpul cerut printre marcaje | 2.140 / 2.140 |
| Încă un câmp marcat, country la întrebările inverse despre capitală | 141 |
| Scrieri personale și citiri din memorie | 285 și 570 |
| Căutări cu rezultat parțial din cauza limitelor existente | 12 |
| Poziții maxime cu execuție completă | 81 din 256 |
| Tokeni maximi cerere și program toolLLM | 809 și 61 |
| Simulare text după căutare | maxim 3.344, 41 peste 1.664 și 28 peste 2.048 |
| Simulare text cu tot cu răspuns | maxim 3.400, 41 peste 1.664 și 29 peste 2.048 |

Limitele sunt neschimbate. În toolLLM programul întreg este emis înainte de a vedea rezultatele. Dacă trecem la generarea textuală pas cu pas, va trebui rezolvată problema de lungime. Am păstrat toate cererile. Aceste exemple controlate nu măsoară capacitatea de a alege sursa sau câmpul din formulări spontane. Pachetul actual are 36.347.746 octeți comprimați, cu 17 baze. Indexarea se reproduce cu `npm run build:knowledge`. `npm run test:knowledge` verifică suplimentar pluralul, două surse succesive, dovezi lipsă, referințe viitoare și izolarea sesiunii.

## 4. Ce informație aduce tipul unei valori

Am ales un [tool automat](browser/value-observations.mjs) cu ieșiri declarate, în locul unor reguli în codificator. `tool.observe-types` primește firul cererii curente. Fiecare `frames.value-kind` arată spre valoarea din citire, tipul, o înregistrare sursă și câmpurile compatibile. Sursa numerică este declarația vm.num.value. Un cuvânt fără dovadă nu produce observație. Nu se schimbă nicio afirmație personală și niciun câmp nu este blocat. Cele două modele pe fire văd aceleași marcaje ca toolLLM. Cele [opt asocieri declarate](worlds/frames/signals.sop) sunt ipoteze făcute de noi. Numele propriu Rose poate avea și dovadă de culoare.

Am păstrat separat două întrebări. Prima măsoară prezența câmpului cerut printre indicii, la fiecare alegere explicită. A doua cere ca mulțimea marcajelor să coincidă exact cu mulțimea cerută pentru întreaga replică. Aici un singur marcaj în plus poate strica o alegere altfel utilă.

| Date | Alegeri de câmp | Înainte → după | Ratate recuperate | Marcaje suplimentare incorecte | Replici cu set exact înainte → după |
|---|---:|---:|---:|---:|---:|
| Antrenare | 315.397 | 83,83% → 92,79% | 28.262 | 43.035 | 69,51% → 66,37% din 301.800 |
| Dezvoltare | 6.638 | 85,40% → 94,40% | 597 | 874 | 70,79% → 68,04% din 6.389 |
| Test | 11.708 | 81,47% → 91,69% | 1.196 | 1.676 | 63,83% → 61,02% din 11.468 |

Pe test, 1.196 din 2.169 de ratări au fost recuperate, adică 55,14%. Un marcaj suplimentar se numără o singură dată pe perechea cerere și câmp. Dintre cele 1.676 suplimentare necerute, 1.356 sunt pentru `place`. Pentru „My club is based in Oslo.” eticheta spune city, iar observația are city și place. Pentru „My conference is in Lisbon.” eticheta spune place, iar observația are tot ambele. Penalizarea este față de ținta înregistrată, chiar dacă un om ar putea accepta și altă descriere.

| Câmp | Ratări recuperate | Marcaje greșite adăugate |
|---|---:|---:|
| Culoare | 476 | 29 |
| Oraș | 402 | 183 |
| Timp | 187 | 38 |
| Loc | 86 | 1.356 |
| Vârstă | 26 | 0 |
| Profesie | 19 | 70 |

Separat, marcaje de dialog noi au apărut la 3.444 din 14.959 cereri de desen (23,02%), 92 din 2.030 de conversație socială și 94 din 515 cu adresă implicită. Un număr de pe un grafic poate sugera vârsta. Aceste cazuri au rămas în lot. **Nu știm încă dacă predicția se îmbunătățește.** Recomand păstrarea observației ca dovadă opțională, cu comparație ulterioară pe aceleași cereri, inclusiv erori de selectare a desenului. Nu am ajustat asocierile după test.

### Încadrarea în limite

În [prima trecere](experiments/schema_tools/markers-expanded.json) cu meniul extins, declarațiile publice repetate au produs 9.950 depășiri la antrenare, 253 la dezvoltare și 565 la test. Rezerva de program de 384 din 2.048 tokeni lasă 1.664 pentru intrare. Am preferat o reprezentare fără pierderi a coloanelor constante și a valorilor egale cu sufixul identificatorului. Declarațiile ocupă 483 în loc de 624 de tokeni. Testul reconstituie tabelul desfășurat și verifică egalitatea exactă, inclusiv ordinea argumentelor repetate.

Comparația inițială se reproduce prin `python experiments/schema_tools/run.py --expanded --workers 18 --out /tmp/expanded.json`. Programul semnalează depășirile după scrierea rezultatului. Pentru forma compactă se folosește `python experiments/schema_tools/run.py --types --workers 18 --out /tmp/markers.json`. Ambele citesc aceleași rețete și rulează un program vechi și traducerea lui în același executor. Observațiile se produc înainte de a primi apelul.

**Rezultatul compact** este [aici](experiments/schema_tools/markers.json). Reexecutarea completă cu 18 procese a durat 3 minute și 56 de secunde. Amprenta traducerii, numărul fiecărui marcaj și exemplele de dezacord sunt identice cu cele ale variantei desfășurate. Zero depășiri la intrarea efectivă, cu un maxim de 1.657 din 1.664. Marja de șapte tokeni nu permite concluzii despre sesiuni mai lungi. Limita de la punctul 3 privește varianta ipotetică în care s-ar adăuga textual rezultatele intermediare.

### Verificări și limite

* `npm test`, `npm run build:knowledge`, `npm run test:knowledge`, `node tools/editor-modules.mjs`, `python tools/check-world-boundaries.py`, `python tools/check-collections.py` și `python experiments/editor/circuits/manifest.py`. Au trecut 36 de teste JavaScript și 74 de teste Python cu `python -m unittest discover -s tests -p 'test_*.py'`. Indexul auxiliar cu surse are 2.751 de rânduri, 1.940 de forme distincte și 153.468 de octeți. Verificarea de vocabular acoperă și generatorul de exemple noi.
* `WIREVM_READER=rvss python tools/capabilities/check-edition.py` verifică arhivele publice și reface rețetele într-un director temporar. Toate cele zece module coincid la nivel de CSV necomprimat, limite, scheme și meniu. Sintaxa cererilor provine din soplang-nlu. Fișierele nu conțin stări intermediare de antrenare.
* Apelul cu patru argumente a trecut din nou prin Chromium cu meniul final, folosind aceleași contracte de export. În mediul local a fost necesar `CHROMIUM_FLAGS=--no-sandbox`, cu un server temporar pe 127.0.0.1 și rezoluție externă dezactivată. Această probă execută doar apelul impus.
* Meniul candidat este în simulator și în verificarea de export local. Interfața utilizatorului, greutățile și antrenarea rămân în așteptare. Nu avem încă un test independent pe comenzi libere de la oameni pentru cele două module noi.

## Proveniența sentimentului

`check-collections.py` scana listele Python și JavaScript. CSV-urile erau în afara controlului. Am păstrat [cele patru clase](worlds/dialogue/lexicon.csv) ale experimentului istoric, cu sursa manuală verificată la `cc555c48` și domeniul declarat. Aceste date nu alimentează editorul. Verificarea refuză acum date fără sursă, clase duplicate și un domeniu nedeclarat în acest fișier. Testul negativ reproduce formatul vechi.

## 5. Identitatea bazei de cunoaștere

Un fișier gzip poate avea octeți diferiți pentru aceeași bază. Compararea înregistrărilor logice ar tolera și modificări în index. Am ales SHA-256 și dimensiunea bazei SQLite necomprimate, cu aceeași versiune SQL.js la scriere și citire. Catalogul nu mai depinde de mărimea gzip. La acest pas, înaintea indexului de relații, pachetul local avea 36.316.631 de octeți comprimați. Citirea este limitată înainte de alocare. Testul cu două niveluri gzip trece pentru ambele și respinge o modificare de un octet. Nu am rulat pe o a doua arhitectură fizică.

Comenzile sunt `npm run build:knowledge`, `npm run test:knowledge` și `npm test`. [Manifestul](worlds/knowledge/build.json) fixează cele 17 baze. Verificarea de recuperare citește 503.500 de intrări indexate, inclusiv cele 449 recuperate.

# Raport anterior · asistentul cu editor · 17 decembrie 2026

**Pentru review.** Am terminat curățenia și pașii 1–3 ai [experimentului cu operații generale](experiments/schema_tools/). Am verificat programe furnizate și intrările celor trei strategii. Aștept decizia proprietarului înainte de antrenare. [Demo-ul public](https://ml-circuits-research.github.io/nlu-demo/) păstrează versiunea anterioară.

Întrebarea rămâne dacă asistentul învață să lucreze cu proprietăți și tipuri nevăzute, fără să piardă din capacitatea de a conversa și desena. Rezultatele de aici spun ce programe poate executa și ce informație poate folosi. Pentru precizia alegerii de către un model avem nevoie de următoarea etapă.

## Ce ar intra în următoarea antrenare

1. Păstrăm starea SOP ca memorie. Intrarea conține cererea curentă, faptele active, referințele recente, întrebările deschise și starea desenului. Niciuna dintre strategii nu primește transcrierea anterioară. Python pornește același [executor JavaScript](browser/editor-vm.mjs) ca în browser.
2. Recomand o restricție din contract pentru o valoare care trebuie justificată de mesaj. Se poate alege numai un `vm.value` provenit din citirea curentă. Aceeași regulă trebuie aplicată înaintea alegerii și la executare. [Calculul](experiments/schema_tools/arguments.json) arată că pentru 16.822 de argumente de dialog din test ar rămâne în medie **6,57 din 55,57** variante. Cele 49 de constante eliminate includ proprietăți grafice. Toate țintele verificate au dovadă în mesaj. Această restricție nu se aplică unui argument care chiar admite valori din catalog.
3. Păstrăm ca observații distincte termenii declarați și sinonimele din WordNet. Niciun marcaj nu poate impune o alegere sau crea un fapt. Datele arată că o potrivire singulară se pierde ușor dacă reunim cele două surse. Proprietățile nemarcate rămân accesibile.
4. Înainte de a conecta noul meniu la rețele, numărul de argumente trebuie calculat din contracte în toate etapele, inclusiv la export. Două apeluri experimentale cer patru referințe. În test, **8.464 din 11.983** cereri structurate folosesc cel puțin unul. [Modelele actuale](experiments/editor/policies.py) și [inferarea în browser](browser/editor-network.mjs) rezervă trei poziții. Experimentul verifică executorul, disponibilitatea argumentelor și intrările, fără a încărca vreun model. Meniul experimental rămâne separat.

## Pașii 1–3

### 1. Contracte și executor

[Proba pe w.person](tests/js/schema-tools.test.mjs) a verificat `make`, `change` și `ask` direct și invers. Motorul importat a anulat complet un lot care includea o vârstă negativă. Tot el a acceptat schimbarea unui nume cu un șir furnizat direct, fără legătură la un fir al cititorului. Am ales tranzacția editorului, cu verificarea dovezilor și anulare. Folosim declarații și vocabular din bibliotecă. Citirea rămâne la soplang-nlu.

[Contractele](schemas/tools/frames/ops.sop) au argumente prin referință. [Modulul](worlds/frames/modules.sop) este o extensie experimentală a dialogului. [Limita explicită](worlds/frames/boundary.json) permite opt tipuri externe. Un singur graf păstrează datele. `frame-link` poate regăsi sau crea provizoriu un copil prin rol. `frame-set` scrie, corectează sau neagă. `frame-lookup` citește și `frame-confirm` verifică. `frame-inverse` și `frame-related` produc mulțimi cu număr de rezultate și legături verificabile. Interogările se opresc la o singură relație. Numărul privește numai obiectele cunoscute.

[Interfața](experiments/schema_tools/frames.mjs) grupează apeluri către primitivele verificate ale editorului. Rezolvarea, clarificarea, răspunsul și căutarea părintelui rămân comune. Avem o relație părinte–copil și un câmp de identificare. Nu avem încă o rețea arbitrară de relații și nici program de dialog pentru a relata o mulțime. Am verificat adăugarea unui câmp de limbă vorbită, refuzul unui act nepermis și al unei referințe private. Acestea sunt teste de contract.

### 2. Traducere și reluare din sursele publice

[Procedura](experiments/schema_tools/translate.mjs) traduce programele cu adrese explicite și păstrează pasul intermediar când este necesar pentru clarificare. Două instanțe independente încarcă aceeași stare inițială. Fiecare avansează exclusiv din propriile rezultate. La fiecare cerere comparăm serializarea completă, răspunsul și SVG-ul. Prima diferență respinge perechea întreagă. Am verificat detectarea unei alte valori valide și a unei referințe ascunse.

| Cereri cu țintă | Antrenare | Dezvoltare | Test |
| --- | ---: | ---: | ---: |
| Dialog cu informație structurată | 314.057 | 6.655 | 11.983 |
| Replici sociale cu aceleași tooluri | 155.163 | 2.100 | 2.030 |
| Desen cu aceleași tooluri | 426.669 | 11.775 | 14.959 |
| Total | 895.889 | 20.530 | 28.972 |

[Rezultatul](experiments/schema_tools/pairs.json) cuprinde 540.048 de sesiuni, cu 945.391 de prezentări cu țintă și 40.425 de pași exclusiv de context. Toate cele 332.695 de cereri structurate au avut efecte echivalente. Zero sesiuni respinse. Ambele interfețe folosesc aceleași primitive de scriere. Ele pot reproduce aceeași eroare din date sau aceeași eroare de interpretare.

### 3. Unde rămâne alegerea dificilă

| Pe 11.983 de cereri structurate din test | Actual | Experimental |
| --- | ---: | ---: |
| Operații selectabile din meniu, inclusiv desen | 60 | 62 |
| Apeluri medii pe cerere | 3,22 | 2,25 |
| Argumente medii pe cerere | 5,90 | 6,18 |
| Argumente legate la fire anterioare deciziei | 70.658 din 70.658 | 74.032 din 74.032 |
| Dintre ele, din catalog | 27.353 | 42.285 |
| Din intrarea curentă, inclusiv firul replicii | 16.972 | 16.972 |
| Din rezultate intermediare | 26.333 | 14.775 |

Sunt cu 30% mai puține apeluri, dar cu 4,8% mai multe argumente totale. În dialog, faptele salvate sunt accesate prin mânerele și rezultatele toolurilor. Nicio țintă de argument de pe aceste programe nu indică direct un `dialog.claim` salvat. [Măsurătorile pe argument](experiments/schema_tools/measurements.json) includ numărul de opțiuni admise după tip la fiecare pas și maximul pe fiecare poziție. Câmpul se alege dintre 15 proprietăți. Pentru rolul unei relații sunt în medie 56,04 opțiuni după tip și 7,04 cu dovadă.

| Câmpul așteptat în 4.648 de întrebări de citire sau da/nu din test | Termeni declarați și leme | Cu sinonime WordNet |
| --- | ---: | ---: |
| Printre cele indicate | 4.218 · 90,75% | 4.234 · 91,09% |
| Singurul indicat | 3.636 · 78,23% | 2.352 · 50,60% |

Întrebările moștenite prin `pending` și `pick` au 270 de adrese deja legate în test și sunt numărate separat. În toate cele 11.708 de alegeri explicite de câmp, inclusiv scrierea, marcajele reunite găsesc 9.539, adică 81,47%. În 7.320 din 11.468 de cereri cu cel puțin o alegere explicită găsesc exact mulțimea de câmpuri. „Where are you based?” indică `place` când ținta e `city`. „What am I up to?” nu indică niciun câmp. Pentru o întrebare fără termen distinctiv, starea anterioară și clarificările contează.

Marcajele apar și în 5.881 din 14.959 de comenzi grafice și 1.408 din 2.030 de replici sociale. Această frecvență arată de ce un marcaj singur nu poate decide că cererea este despre un fapt din dialog. Nu avem aici o rată a greșelilor de rutare.

Am rulat din nou [întregul control](experiments/schema_tools/README.md#measurements-before-fitting) după ce scrierea inițială a declarațiilor suplimentare depășea bugetul toolLLM pe 13 cereri de antrenare și 26 din test. Antetul comun grupat pe tip păstrează ID-urile și valorile. Maximul a scăzut de la 1.739 la 1.582 de tokeni de intrare. Programul cel mai lung ocupă 75 de tokeni. Rămân 384 de tokeni rezervați din 2.048. Maximul celor două intrări pe fire este 165 de poziții dinamice din 256. Nu am tăiat cereri sau mărit bugetele. Nicio depășire pe cele 945.391 de cereri cu țintă. Am verificat codarea comună, tokenizarea și accesibilitatea referințelor. Alegerea efectivă a unui apel cu patru argumente rămâne de implementat în rețele și export.

### Reproducere și revizii

Din rădăcina sop-wireVM în mediul Python al proiectului, cu dependențele Node, repo-urile surori din [instrucțiuni](experiments/editor/circuits/#reproduction) și tokenizerul FunctionGemma instalate, se pot reproduce [perechile](experiments/schema_tools/pairs.json), [măsurătorile](experiments/schema_tools/measurements.json) și [calculul opțiunilor](experiments/schema_tools/arguments.json).

```sh
export PYTHONPATH=.:experiments/editor
python experiments/schema_tools/run.py --workers 16 --out /tmp/paired.json
diff -u experiments/schema_tools/pairs.json /tmp/paired.json
python experiments/schema_tools/run.py --workers 16 --measure --out /tmp/measurements.json
diff -u experiments/schema_tools/measurements.json /tmp/measurements.json
node experiments/schema_tools/arguments.mjs > /tmp/arguments.json
diff -u experiments/schema_tools/arguments.json /tmp/arguments.json
npm test
python -m unittest discover -s tests -p 'test_*.py'
```

Pe această mașină, prima execuție a durat 134 de secunde și repetarea cu toate măsurătorile 200 de secunde. Am folosit 16 procese CPU. Toate cele 73 de teste Python și 32 JavaScript au trecut. Reviziile sunt `93594f59` pentru operații, `4ecf397e` pentru perechi și `3b4ebf3a` pentru măsurători.

## Ce s-a schimbat în urma review-ului

| Punct | Schimbare verificabilă | Limită sau decizie |
| --- | --- | --- |
| Motorul vechi | `f1a23a5f` mută skillurile vechi, adaptorul psys2, probele și notele vechi în [arhivă](archive/). [Importul](sopworld/IMPORTED.md) documentează proveniența. Datele și manifestul inițial sunt păstrate. | `cd sopworld && npm test` a dat 1.093 reușite, 12 omise și una marcată pentru mai târziu. Nicio eroare. |
| Scheme | `a98a5ed3` și `03ffb8df` separă [contractele](schemas/tools/) de [stare](schemas/worlds/editor/), retrag generația veche de dialog și verifică un proprietar per tip, importuri și motivul unei familii. [Inventarul celor 65 de lumi](schemas/worlds/README.md#application-decision-for-review) prezintă și corespondențele posibile. | Folosim direct schemele k.* pentru cunoaștere și w.person pentru o parte din vocabularul experimentului. Un obiect editabil și o afirmație externă au origini și permisiuni diferite. |
| Identitate | `46363403` separă ID-ul de rol. [Testul](tests/test_editor.py) acoperă persoane distincte cu același rol și ambiguitate. | Am implementat separarea înainte de a cere acordul distinct pentru soluția de identitate. Rămâne de revizuit. [Limite](open-issues.md) legate de mai multe roluri pentru aceeași persoană și lipsa exemplelor pentru alegerea `fresh.person`. |
| Date | `82ed8958` reconstruiește fluxul din [ediția CSV comprimată](https://github.com/ml-circuits-research/sop-llm-dataset/tree/f7db57de5375982ca7b8f73831c18a0491d700bf/dataset/assistant/editor-circuits-v1). Modulele au amprente de schemă și meniu. Citirile și programele rămân, observațiile se recalculează. | Modulele anterioare sunt surse istorice. [Procedura](experiments/editor/circuits/) reproduce amprenta și împărțirea fără fișier privat. |
| Proveniența modelelor | `0a77b2dd` fixează un singur [meniu](worlds/editor/application.json), elimină selecția prin variabile de mediu și verifică [lanțul de publicare](experiments/editor/circuits/lineage.py). | Pentru [distribuțiile istorice](experiments/editor/circuits/releases.json) versiunile datelor sunt reconstruite după manifeste. Amprenta fluxului exact lipsește la primele două. |
| Procedură | `2b980875` actualizează [teach-twire](.claude/skills/teach-twire/SKILL.md) cu regulile de proprietate, verificări și integrarea în setul public. | Orice schimbare a toolurilor cere reluarea programelor și verificarea efectelor. |
| Liste de cuvinte | `ab2f9770` adaugă [verificarea](tools/check-collections.py) codului activ, generatoarelor și a simbolurilor declarate, inclusiv în JavaScript. O justificare în inventar nu permite singură un cuvânt nou. | Este analiză statică. O ramură individuală sau o expresie construită dinamic poate scăpa. |
| Indicii și corecții | `d2618646` elimină drumurile sintactice și clasele de valori alese manual. Encoderul folosește doar structura firelor. Am scos corecția suplimentară de ordine din scor. | Orice marcaj semantic al experimentului este un fir observabil, cu sursă. |
| Vocabular | `323b3130` și `03ffb8df` folosesc paleta din k.colours, o singură sursă de pronume și o proiecție verificabilă a tipurilor din k.words. Formulările gesturilor sunt date. | Regula pronumelor și câmpurile cu o valoare rămân alegeri simbolice. Probele au folosit dialoguri simulate. |
| Generatoare și evaluare | [Amestecul](experiments/editor/client-mix.csv) și [sursele](experiments/editor/client-pools.csv) sunt declarate. Am exclus cele 140 de cereri de dezvoltare și cele 125 de test etichetate prin tipare WebMeet. | Cele 10.853 de prezentări WebMeet de antrenare au etichete aproximative. Avem nevoie de comenzi reale cu efecte adnotate independent. |
| Simulator | `34993d4d` folosește starea SOP și identificatorii actuali ai cititorului pentru toolLLM. Schimbarea unui element impune publicarea observației complete. [Profilul](worlds/editor/state.sop) permite scrierea numai în zona declarată. | Rămân active [limitele](worlds/editor/limits.json) documentate. Studiul de sensibilitate așteaptă o decizie ulterioară. |

### Ce știm despre etichete

Am reexecutat [986.081 de pași](experiments/editor/circuits/migration-effects.json) cu programe furnizate, inclusiv pașii de context și cele 265 de cazuri excluse din evaluare. [Controlul semantic](experiments/editor/circuits/semantic-check.json) acoperă independent efectul cerut de scenariu în 675.209 din 945.391 de prezentări cu țintă. Pentru 270.182 avem doar verificarea execuției. Nici măcar verificarea efectului nu dovedește că orice reformulare exprimă intenția scenariului. Etichetele slabe rămân identificate.

[Verificarea contractelor](experiments/editor/circuits/runtime-contracts.json) a exercitat toate cele 60 de tooluri. În [1.200 de sesiuni simulate](experiments/editor/circuits/provider-check.json) am verificat 1.320 de răspunsuri cu valoare, 120 de clarificări și 120 de cazuri fără informație. [Sesiunile exclusiv de dialog](experiments/editor/circuits/sessions.json) au cel mult șapte cereri. Cele mixte ajung la 13. Toate cele 559 de sesiuni cu cel puțin zece cereri includ desenare. Nu avem dovada unei conversații libere coerente de 10–20 de replici.

## Cunoașterea recuperată și căutabilă

[Buildul SQLite](worlds/knowledge/) folosește schemele importate, cu 17 fișiere comprimate în 11 domenii. În total sunt **36.316.652 de octeți**, iar fișierul cel mai mare are 4.951.563 de octeți comprimat. `npm run build:knowledge && npm run test:knowledge` reconstruiește pachetul în `runs/knowledge`. În Git păstrăm sursele, procedura, amprentele și testele.

În cele [opt fișiere](worlds/knowledge/recovered.json) erau în total 449 de fire. Citirea inițială respinsese fișierele întregi. Am recuperat 191 de înregistrări izolând componentele, 45 prin expunerea tipului declarat `k.charts.rank` și șase prin verificarea expresiei `fly away` în catalogul acțiunilor. Celelalte 207 sunt afirmații parțiale cu identitate și sursă. Le păstrăm separat, fără completarea atributelor lipsă. [Controlul SQLite](tools/knowledge-recovery.mjs) a recitit toate cele 449, cu verificare pe ID, conținut, fișier, amprentă și prezența licenței.

[Auditul](schemas/worlds/fact-audit.json) acoperă 1.526 de fișiere. În pachet intră 503.293 înregistrări complete și 207 afirmații parțiale, cu 499.705 identificatori distincți. Toate cele 503.500 au cheie directă sau prin referință declarată. Cele 7.188 de fire de vocabular core.word și 9.964 de alte fire din afara k.* sunt contabilizate separat. O interogare poate fi limitată la un extras și indică dacă mai există rezultate.

`tool.knowledge-find` a citit date din mai multe domenii prin SQL.js. Funcționează ca furnizor separat. Înainte de includerea în meniul învățat trebuie reprezentate argumentele repetate de sursă sau un set de surse printr-un singur indicator. Nu am modificat demo-ul.

## Pasul următor cere acord

1. Revizuim contractul pentru proveniență, capacitatea de patru argumente, limitele relațiilor și decizia privind noile observații. Păstrăm comenzile de desen neschimbate în comparația de dialog.
2. După acord, pregătim adaptoarele de antrenare și export cu aceleași scheme. Comparăm interfața actuală și alternativa pe toolVSS, wireVSS și toolLLM de la FunctionGemma 270M. Repetăm cu inițializări diferite, alegem pe dezvoltare și raportăm variația. Nu atribuim semnificație unui câștig mai mic decât variația dintre rulări.
3. Fiecare model continuă din rezultatele propriilor apeluri. Măsurăm alegerea, starea, răspunsurile justificate, clarificările, efectele nesolicitate și sesiunile complete pe cele 28.972 de cereri eligibile, separat pe 240 de dialoguri de 12 pași. [Suprapunerea](experiments/editor/circuits/overlap.json) arată 5.552 de cereri identice textual cu cel puțin o cerere din antrenare. Separăm cele 23.414 formulări nevăzute după normalizare.
4. Reținem tipuri și proprietăți întregi în afara antrenării, redenumim identificatorii păstrând vocabularul și încercăm o schemă nefolosită, de exemplu w.preferences. Orice test folosit pentru alegerea designului devine diagnostic. Pentru concluzia finală rezervăm dialoguri noi, cu efecte cunoscute. Extinderea la desen și integrarea în demo sunt decizii ulterioare.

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

## Operații pe selecții și întrebări întrerupte · rezultate din 18 decembrie

[Comparația pe fiecare caz](experiments/expanded/results/matrix.csv) și [metoda](experiments/expanded/README.md) includ meniul publicat de 66 și extensia de 95. Terra a rezolvat 15/20 (75%) și 20/20 (100%) la desen, respectiv 1/11 (9,1%) și 9/11 (81,8%) la întrebările persistente. O confirmare suplimentară înaintea ștergerii a pierdut proba strictă. La cealaltă ratare a rămas fără întrebare deschisă după un răspuns necunoscut despre oraș. Doar reluarea săgeții are aici toate întârzierile de 0–3 ture. Operațiile suspendabile sunt declarate explicit. Reluarea arbitrară a oricărui tool și istoricul complet al subiectelor rămân deschise.

Am publicat în [demo](https://ml-circuits-research.github.io/nlu-demo/) apiLLM cu 95 de operații (1b514d7). Chromium a verificat ambele pagini, consimțământul, Save/Open și strategiile locale, cu 62 de cereri simulate către furnizor. Cele 28 de fișiere verificate au ajuns în Pages. Modelele locale păstrează meniurile antrenate. Panoul de mai sus este rezervat verificării funcționale.

## Experiment de context · protocol fixat înaintea comparației

**Unitatea este cererea curentă.** Din 864.502 exemple comune train am putut prezenta 590.206 (68,3%) după minimum zece schimburi și peste 100 de fire publice, fără catalog, sintaxa cererii sau rezultatele ei. Fiecare prefix conține 34–48 de intervenții anterioare deja executate. Avem 2.048 de prefixe sintetice distincte. Ele testează rezistența la informație secundară. Numărul de istorii naturale care cer folosirea unei informații vechi este o măsură separată. Datele originale rămân disponibile în întregime.

La 172.712 cereri am prevăzut deliberat pornire scurtă, pentru a păstra experiența de început. La 101.584 am păstrat starea inițială după nepotriviri. Cele mai frecvente sunt răspuns modificat și coliziune între entități. Raportăm separat 89.412 în care se schimbă numai formularea prevăzută de același grup din catalog la alt indice de tură. Nu folosim rezultate viitoare în intrarea modelului.

Comparația are trei variante pentru fiecare politică cu două treceri pe legături, pornind din aceleași greutăți și stare AdamW de la trecerea 4. Eșantionarea după sesiune la 10% oferă 84.903 ținte, dintre care 58.430 cu preistorie verificată. Adăugăm 4.990 de locuri comune, pentru 89.893 de cereri la fiecare variantă. O trecere parțială, 352 de actualizări cu aceleași loturi. Păstrăm rata și ceasul optimizatorului din antrenarea completă. Prezența istoricului este singura schimbare între primele două variante. A treia înlocuiește aceleași 4.990 de locuri de control cu 4.554 de cereri simulate și 436 compuse, câte o prezentare. Comparăm efectul autonom pe cele 20.604 de cereri de dezvoltare și separat pe domenii. Păstrăm și punctul de pornire la selecție. Testul nu decide alegerea. Un astfel de pilot nu stabilește că modelul a atins un plafon sau ținta de 90%.

## Acoperire și transfer · 18 decembrie, după primele rulări

[Catalogul noilor scenarii](experiments/use_cases/results/extended.csv) și [cele 95 de operații](experiments/use_cases/results/operations.csv) descriu cererile disponibile, înainte de orice repetare. Cele trei suplimente au 3.892 ținte de antrenare, 484 de dezvoltare și 486 de test. Nouă operații noi au numai 24 de cereri de antrenare și 3 de test fiecare. [Cele două cazuri excluse](experiments/use_cases/results/excluded.csv) păstrează și problemele cititorului. Pilotul local de mai sus are 66 de operații. Din aceste trei suplimente a folosit doar cele 436 de cereri compuse.

[Protocolul de transfer](experiments/augmentation/transfer/README.md) folosește aceleași 515 cereri din 152 de sesiuni separate. Lăsăm fiecare model să aleagă toate apelurile. În a doua măsurătoare refacem doar starea de intrare înaintea fiecărei cereri. Sesiunile sunt înregistrate, interlocutorul nu se adaptează răspunsurilor.

| Date adăugate, la trecerea 5 | Cu starea proprie, fără → cu | Cu starea corectă, fără → cu |
|---|---:|---:|
| [774 revizuite, toolVSS](experiments/augmentation/results/transfer-toolVSS-matched-five.json) | 30 → 43 | 99 → 172 |
| [774 revizuite, wireVSS](experiments/augmentation/results/transfer-wireVSS-matched-five.json) | 48 → 41 | 138 → 187 |
| [937 libere, toolVSS](experiments/augmentation/results/open-transfer-toolVSS-matched.json) | 40 → 35 | 114 → 143 |
| [937 libere, wireVSS](experiments/augmentation/results/open-transfer-wireVSS-matched.json) | 50 → 55 | 148 → 169 |

Cu selecția pe dezvoltare pentru cohorta revizuită, [toolVSS](experiments/augmentation/results/transfer-toolVSS-selected.json) urcă de la 30 la 49, [wireVSS](experiments/augmentation/results/transfer-wireVSS-selected.json) păstrează aceleași greutăți și 58/515. La cele 937 libere, diferența autonomă pentru wireVSS are interval de 95% între −0,2 și +2,3 puncte, cu reeșantionare pe sesiuni. Faptul că o replică devine mai ușor de rezolvat din starea ideală nu asigură o conversație coerentă. Pentru reproducere folosiți evaluate_transfer.py din ghid cu train reviewed-steps sau open-first, eval independent-transfer și perechea original/5, simulated/5 pentru fiecare arhitectură. [Jurnalul open-first](experiments/augmentation/results/open-first.json) identifică ponderile.

### Următorul control pe cereri compuse

Pe cele 53 de cereri compuse de dezvoltare, wireVSS cu simulări produce la 44 un început corect ca tipuri de operații, apoi se oprește înainte de capăt. Verificăm și argumentele. Toate cele 53 de programe țintă se pot executa și reproduc toate fragmentele afișate. Întrebarea este dacă 436 de exemple văzute o dată au suficientă influență. Refolosim exact cele 4.990 de locuri din pilot. Păstrăm cele 436 originale și ocupăm celelalte 4.554 cu aceleași intenții compuse în istorice diferite din train, prin reluare. Fiecare cerere păstrează toate răspunsurile și efectele. Baza de comparație este varianta cu istoric și 4.990 de exemple obișnuite. Acest test schimbă amestecul de date. Formulările suplimentare independente rămân o problemă deschisă. Păstrăm părintele, loturile, optimizatorul, meniul și criteriul de selecție pe toată dezvoltarea. Raportăm toate regresiile. Nu alegem greutăți pe test.

### Corectarea amestecului · înaintea reluării

Am verificat expunerea efectivă a modelelor mici. Cele 84.903 poziții din eșantionul comun omit complet cele patru module suplimentare vechi. Din celelalte 4.990, controlul mai avea doar 23 de cereri identity, una implicit, 13 knowledge și 5 paired. Varianta cu cereri compuse le-a înlocuit pe toate. A rezolvat 10.646/11.506 la desen și 5.304/8.197 la dialog cu wireVSS, însă numai 89/901 la suplimente, inclusiv 0/468 la identity. Prin urmare comparația între amestecuri nu izolează efectul adăugării de date noi asupra abilităților vechi.

Repetăm varianta compusă cu ambele modele, înlocuind o parte dintre cererile comune scurte cu exemple din cele patru module vechi în ponderile relative ale antrenării inițiale. Fiecare număr e produsul rotunjit dintre cele 89.893 de prezentări și ponderea modulului în trecerea completă. Eșantionăm fără înlocuire numai din train. Păstrăm toate cele 4.990 de prezentări compuse, cele 58.430 de contexte prelungite, ordinea locurilor, părinții, cele 352 de actualizări și criteriul de alegere pe 20.604 cereri. Măsurăm separat cât se recuperează din cele 901 și cât se păstrează din cele 53 de cereri compuse.

## Comparație fixată înainte de antrenare · fiecare replică devine o țintă

Sesiunile de antrenare din editor-multipart-v1 conțin 436 de cereri finale și 1.068 de replici pregătitoare. Până acum doar ultimele 436 au produs ținte în acest modul. Cele 1.068 apar în starea executată. Verificăm cerința proprietarului ca fiecare pas valid să poată fi învățat. Selecția folosește **toate** replicile de pregătire din train, o singură dată, indiferent de text sau de rezultatele de evaluare. Păstrăm fișierul inițial. Nu antrenăm pe variantele din dezvoltare, test sau istoricul proprietarului.

Comparăm `retained` și `steps` de la aceleași greutăți și același AdamW. Înlocuim 1.068 dintre exemplele comune scurte, alese aleator cu seed 731, cu aceste replici executate la starea lor inițială. Ambele variante păstrează cele 3.931 de prezentări suplimentare vechi, 4.990 de prezentări ale cererilor compuse și toate cele 62.931 de contexte lungi. Bugetul rămâne 89.893 de cereri în 352 de actualizări. Măsurăm la ambele modele efectul autonom pe întreaga dezvoltare, plus cât de corect reconstruiesc singure starea înaintea celor 53 de cereri compuse și câte cereri rezolvă cu propria stare. Nu folosim rezultatele de test la alegerea variantei. Comparația între rețete rămâne exploratorie, cu o singură inițializare de model.

### Diagnostic după publicare · conversații compuse după multe introduceri

Folosim cele 53 de cereri compuse din dezvoltare după câte 34–48 de introduceri independente din dezvoltare. Repetăm cu versiunile publice dinainte și cu cele două variante steps. Verificăm mai întâi că adăugarea istoricului păstrează răspunsurile și efectul fiecărei referințe. Alegem istoriile fără predicții. Raportăm incompatibilitățile. Fiecare model începe de la lumea goală, produce toate turele și răspunde la cererea finală. Comparăm cu aceeași întrebare după istoric corect, verificând separat răspunsul afișat și efectul global. Numărăm câte lumi ale modelului ajung efectiv la peste 100 de fire. Nu folosim acest diagnostic la selecție. Este o probă sintetică dură, cu multe introduceri consecutive și puțină varietate de acte.
