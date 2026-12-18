# Puncte semantice · verificare independentă

Am rulat scriptul original pentru cele trei module SODA și modulul rezervat, separat pe CPU.
Rezultatele se reproduc. Codul de 64 de dimensiuni alege corect 43,56% dintre replicile din panoul de 100 și 69,01% pe panoul din aceeași conversație fără istoricul vizibil.
Aș păstra obiectivul de ordonare a continuărilor. O stare pentru planificare trebuie să rețină și dovezile care pot schimba ieșirile disponibile.

## Reproducere

Ramura `claude/semantic-points-small-check`, commit `0607577019552d660cce96fa97f7b354b2ebc103`. Director de lucru separat, HEAD detașat, 10 nuclee CPU în loc de două. Scriptul [run_all.sh](../experiments/semantic_points_small_check/run_all.sh) are aceeași amprentă Git înainte și după verificare. Niciun model de limbaj preantrenat. WordNet este o resursă lexicală. Toate cele nouă antrenări au durat împreună 33 min 9 s, inclusiv pregătirea și evaluarea. [Jurnal](rulare.log) · [Rezultate](rezultate) · [Audit](audit.json) · [Codul auditului](audit.py).

| Metoda | 100 de candidați | Aceeași conversație integrală | Aceeași conversație fără istoricul vizibil |
|---|---:|---:|---:|
| Alegere aleatoare | 1% | 13,23% | 23,51% |
| TF-IDF pe tot contextul | 25,14% | 0,06% | 29,58% |
| Roluri, WordNet și coocurențe | 40,58% | 35,00% | 68,99% |
| A doua inițializare | 40,82% | 35,40% | 69,25% |
| Cod de 64 de dimensiuni | 43,56% | 34,32% | 69,01% |
| Cod de 16 dimensiuni | 33,56% | 37,32% | 66,60% |
| Cod de 8 dimensiuni | 23,46% | 38,44% | 62,51% |
| Numai identități lexicale și roluri | 38,04% | 35,90% | 68,66% |
| Identități și roluri, a doua inițializare | 37,98% | 35,58% | 68,07% |
| Control fără roluri | 39,40% | 26,88% | 63,23% |
| Regresie prin cosinus | 7,36% | 26,92% | 43,74% |

## Cât de greu e testul

Am verificat implementarea și am reconstruit eșantionul fix din datele rulării. Evaluarea folosește 5.000 de poziții din 3.730 de conversații. Mai multe poziții pot avea istorice suprapuse. Intervalele calculate cu pozițiile independente pot fi prea înguste.

* [Separarea datelor](../experiments/semantic_points_small_check/extract.py#L32-L39) se face după module. Din modulul rezervat intră 7.259 conversații marcate train și 815 marcate test. Niciun identificator și nicio conversație integrală cu text normalizat identic nu se suprapun peste cele 22.024 de conversații de antrenare. Dintre cele 5.000 de ținte, 583 mai apar ca text la antrenare, 53 împreună cu replica dinainte și 39 cu întregul context vizibil. Pe cele 4.417 ținte cu text nou, codul de 64 alege corect 1.844, adică 41,75%. Este recunoașterea unei continuări oferite printre candidați.
* [Inventarul de cuvinte](../experiments/semantic_points_small_check/run.py#L34-L56) include ambele mulțimi. Codurile sunt determinate din identitate. [Coocurențele](../experiments/semantic_points_small_check/points.py#L54-L80) și [frecvențele de document](../experiments/semantic_points_small_check/tfidf_control.py#L46) sunt calculate exclusiv pe antrenare. Nu am identificat utilizarea replicilor de test pentru ajustarea ponderilor.
* [Perspectiva vorbitorului](../experiments/semantic_points_small_check/run.py#L72-L80) folosește autorul țintei pentru a marca istoricul. În 37 dintre cele 5.000 de poziții acesta coincide cu autorul ultimei replici. Aici se furnizează informație din viitor dacă la utilizare vorbitorul următor nu este fixat.
* [Cele 99 de alternative](../experiments/semantic_points_small_check/run.py#L94-L107) sunt extrase cu revenire. 58 dintre cele 495.000 de extrageri provin chiar din conversația țintei, 66.889 sunt replici de început, iar 948 din 5.000 de panouri conțin texte negative repetate. Diferențele de temă, persoană și etapă a dialogului pot ajuta. Candidații sunt aceiași pentru TF-IDF. Egalitățile sunt pierderi.
* [Panoul din aceeași conversație](../experiments/semantic_points_small_check/run.py#L113-L128) fără istoric conține 4.895 de poziții. Mediana este de **cinci candidați cu tot cu răspuns**, iar 537 de poziții au doar doi. În 653 de poziții toate alternativele vin de la celălalt vorbitor, iar în 2.918 toate sunt mai târzii decât ținta. Codul nu primește indicii lor cronologici. Aceste observații identifică posibile scurtături prin stil și fază, fără să măsoare contribuția fiecăreia la scor.
* [Controlul fără roluri](../experiments/semantic_points_small_check/points.py#L125-L129) pierde și auxiliarele, forma și pronumele reprezentate ca atomi. Nu se poate atribui întregul avantaj legării rolurilor. Scăderea la reintroducerea istoricului arată concurența cu replicile precedente. Procentul de 35% nu este o rată a repetării într-un dialog liber.

## Legătura cu spațiul de navigare

[Rețeaua](../experiments/semantic_points_small_check/run.py#L153-L165) vede cel mult patru puncte a câte 1.024 de componente. În [funcția de pierdere](../experiments/semantic_points_small_check/run.py#L180-L188) un strat liniar învățat proiectează fiecare răspuns candidat în spațiul mic. Modelul prezice acolo direcția continuării preferate. El este recompensat pentru diferențierea continuării reale de alte replici.

Un contraexemplu pentru [starea predictivă](../../sop-wireVM/docs/specs/DS/DS38-predictive-navigation.md) folosește două trasee care revin la aceeași intersecție. Cu cinci replici în urmă a fost observat un reper diferit, care stabilește care ieșire este permisă. Ultimele patru replici și rolurile sunt identice. Cele două intrări în rețea sunt identice și vor da aceeași predicție. Această limită rămâne chiar dacă am mări codul. În plus, [agregarea propozițiilor](../experiments/semantic_points_small_check/points.py#L144-L152) pierde ordinea lor, iar [extragerea relațiilor](../experiments/semantic_points_small_check/frames.py#L38-L42) pierde markerul relației.

Codul este un candidat pentru ordonarea unor ieșiri deja susținute. Pentru orientare aș păstra separat graful dovezilor, constrângerile active, obiectivele rămase și rezultatele acțiunilor. Testul decisiv ar cere ca schimbarea unei dovezi mai vechi să schimbe direcția atunci când schimbă ieșirea permisă. În această verificare nu am rulat propunerea extinsă, nu am făcut merge și nu am conectat experimentul la demo.
