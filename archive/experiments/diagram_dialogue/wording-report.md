# Cât transferă toolVSS la comenzi noi

Pe 128 de dialoguri noi, am comparat aceeași politică folosind întâi datele inițiale, apoi și formulări generate pentru client.<br>
Reușita a trecut de la 60 la 63. La cele 96 de sarcini care cer o editare la final, reușita a scăzut de la 60 la 52.<br>
Ne oprim pentru decizie. Nu este demonstrată o îmbunătățire generală și cererea ulterioară pentru demo este separată de experiment.

[Protocol publicat înaintea antrenării](https://github.com/ml-circuits-research/sop-wireVM/blob/d96c2b77/experiments/diagram_dialogue/wording.md) · [Dialoguri și SVG](wording-examples/) · [Rezultate](wording-results.json) · [Confuzii](operation-confusions.csv) · [Date și trasee](https://github.com/ml-circuits-research/sop-llm-dataset/tree/13b047955c30173981e490297364898f0ea00eca/dataset/toolVSS/diagram-wording-v1)

## Rezolvări autonome

| Asistent | Total din 128 | Verbe noi din 32 | Capcane din 32 | WebMeet din 32 | Fără editare din 32 | Perechi complete din 16 |
|---|---:|---:|---:|---:|---:|---:|
| Suprapunere lexicală | 0 (0%) | 0 | 0 | 0 | 0 | 0 |
| Qwen4 local | 94 (73,4%) | 29 | 23 | 20 | 22 | 11 |
| toolVSS cu roluri, date inițiale | 60 (46,9%) | 28 | 16 | 16 | 0 | 8 |
| toolVSS cu roluri, date extinse | 63 (49,2%) | 24 | 14 | 14 | 11 | 7 |

Datele extinse câștigă 15 dialoguri și pierd 12. Diferența este de +2,34 puncte procentuale, cu interval de 95% între −6,40 și +11,11 prin 10.000 de reeșantionări ale celor 112 familii, menținând perechile împreună. Unele familii împart și alte formulări. Intervalul descrie acest panou, nu diversitatea limbii în general.

Pe cele 96 de situații din **pilotul anterior**, cu altă distribuție a sarcinilor, rezultatele martor sunt 85/96 și 90/96. Modelul de atunci rezolva 96/96. Nu folosim acea cifră pentru alegerea variantei de acum. Noul experiment schimbă împreună meniul și reprezentarea, iar a doua antrenare schimbă și volumul și tipurile de situații. Nu izolează contribuția fiecărei componente.

### Ce înseamnă greșelile

- Pe verbele noi apar 24 de succese ale modelului extins. Distribuția rămâne ușor de anticipat. Primele două cereri sunt mereu adăugarea și legătura. Chiar și cu alte verbe, rolurile și cuvinte ca „node” sau „arrow” pot indica operația. Proba nu dovedește că modelul a învățat sensul unui verb necunoscut.
- La capcane, ultimele mesaje au aceleași nume, culori și obiecte accesibile. 7 din 16 perechi sunt rezolvate în ambele direcții. 18 din 32 de dialoguri ajung la ultima cerere. Pe toate cele 18 modelul extins alege tipul corect de editare. Doar 14 se termină corect. Perechea măsoară inclusiv rezolvarea începutului comun.
- Pe WebMeet, 20 din 32 ajung la cererea originală. 19 aleg schimbarea culorii, una alege o săgeată, 14 se termină corect. Toate cele 32 sunt cereri de culoare pe obiecte numite prin cuvinte comune cu minuscule, selectate înainte de rulare. Fișierele fuseseră scanate în pilot, dar textele selectate sunt în afara citirilor rVSS și a evaluării de atunci. Cele 1.124 vechi au fost folosite numai pentru diagnosticul meniului.
- Modelul extins se oprește prematur de 15 ori la adăugarea inițială. În toate cele patru redenumiri cu „rechristen” alege mărirea. [Matricea completă](operation-confusions.csv) numără scrierile și opririle încercate, inclusiv cele cu argumente greșite. Căutările și întrebările sunt în trasee. O cerere la care asistentul nu ajunge nu apare ca o operație încercată.

### Comenzi care nu trebuie să schimbe desenul

| Politică | Comentarii atinse | Editări făcute | Cereri nesuportate atinse | Editări făcute | Dialoguri integral corecte |
|---|---:|---:|---:|---:|---:|
| Lexicală | 8/16 | 8/8 | 8/16 | 8/8 | 0/32 |
| Qwen4 | 13/16 | 0/13 | 14/16 | 0/14 | 22/32 |
| Date inițiale | 13/16 | 12/13 | 13/16 | 13/13 | 0/32 |
| Date extinse | 9/16 | 1/9 | 10/16 | 5/10 | 11/32 |

O singură încercare de editare respinsă se adaugă la cele 25 de editări greșite ale modelului cu datele inițiale. Compoziția cazurilor atinse diferă. Politica extinsă poate face încă modificări nedorite, cum ar fi etichetarea săgeții cu „copies” la „Print two copies for me.” O oprire sigură nu garantează o replică naturală. Editorul dă aceeași confirmare de neînțelegere la oprire.

## Dacă o singură piesă ar fi corectă

Reluăm toate cele 128 de conversații și furnizăm ajutor din scopul privat numai la piesa indicată. Restul alegerilor rămân ale modelului. Numerele sunt rezultate asistate. Câștigurile nu se adună.

| Ajutor | Date inițiale | Date extinse |
|---|---:|---:|
| Fără ajutor | 60 | 63 |
| Tipul editării sau oprire | 76 | 70 |
| Argumente pentru editarea potrivită | 83 | 79 |
| Căutare și capetele săgeții, cu direcția lăsată politicii | 60 | 63 |
| Întrebare și câmpul de clarificat | 65 | 85 |
| Redare, fără respingere vizuală de substituit | 60 | 63 |

[Codul intervențiilor](wording_eval.py) păstrează meniul, inclusiv toate proprietățile la apelul de modificare. Când oferim doar tipul editării, nu corectăm o întrebare greșită. Când oferim argumentele, alegem o modificare legală care poate atinge starea cerută. Dacă o greșeală anterioară o face imposibilă, intervenția nu inventează o soluție. Redarea nu a respins nicio modificare la evaluarea autonomă. Aceste măsurări nu sunt limite universale de performanță.

Cel mai mare câștig potențial pentru modelul extins vine din clarificare. Din 36 de întrebări puse, de 24 de ori cere sursa deși omului îi mai rămânea să indice destinația. La „For the arrow, use the orange node as the source.” găsește nodul portocaliu și întreabă tot de sursă. Testul are o asimetrie importantă. Toate cele 48 de cereri cu informație lipsă cer clarificarea destinației. Un sistem care ar întreba mereu același lucru la o lipsă ar fi avantajat. Înaintea unei decizii de implementare trebuie ținut cont de asta. Nu am încercat o altă variantă.

## Cum am separat analiza de alegere

[Verificarea înainte de antrenare](menu-audit.json) a găsit apelul corect în toate cele 1.124 de cazuri vechi. În 844 există și o posibilitate de a lua „Thanks” sau „I” drept nume. În toate cele 423 de exemple relevante, rVSS separă „Thanks” ca discurs. Faptul că meniul îl admite nu înseamnă că îl și alege.

Numele posibile sunt toate valorile textuale ale cititorului care nu dublează un nume. [Politica](../../wirevm/tools/drawing_policy.py) leagă identificatorii și valorile candidate de tipurile, rolurile și căile de referințe din circuit, de verbul care le guvernează, de rezultatele căutării și de întrebarea deschisă. Păstrează suprapunerea bipolară VSA și ponderile discrete învățate. Lipsesc scorurile de poziție, de majusculă, de cuvinte vecine și de numărare a numelor. Nu există coeficienți manuali rămași în priorul învățat. Valoarea lui este zero pentru toate opțiunile. Nucleul de execuție rămâne cel declarat prin contracte și [catalog](../../worlds/drawing/catalog.csv), inclusiv culorile, proprietățile și formularea întrebărilor. Programul lexical este un reper separat. Bugetul, regularizarea și lățimea VSA sunt hiperparametri comuni.

[Auditul datelor](wording-audit.json) a găsit zero mesaje identice, zero șabloane comune după substituirea valorilor și zero apariții ale verbelor rezervate. Această verificare de șabloane nu grupează sinonime. Citirile de test sunt valide structural în 342/342 de mesaje distincte.

- Qwen4 a scris 1.632 de propuneri de replici ale omului. Programul a păstrat 1.174 și a respins 458, dintre care 379 cu sens insuficient confirmat. A folosit toate cele 1.174 de forme în 23.468 de intervenții inclusiv răspunsuri. Zero intervenții au necesitat formularea de rezervă. [Filtrul](wording_data.py) caută indicii pozitive ale intenției, conservarea parametrilor și orientarea săgeții. Apariția unui verb potrivit nu garantează fidelitate. Acest cod aparține clientului simulat și nu intră în pachetul de inferență.
- Am reluat cu noul meniu cele 4.010 dialoguri valide inițiale. Extinderea a adăugat 4.010 reformulări ale acelorași obiective și 1.792 de dialoguri cu ambele capete numite și finaluri diferite. Din 5.802 adăugate, 5.730 permit un traseu verificat. 31 au o citire invalidă, iar în 41 lipsește un argument ca valoare separată. [Raportul cititorului](https://github.com/ml-circuits-research/soplang-nlu/blob/c78c676/docs/handoffs/wirevm-readers.md) păstrează exemplele. Nu am introdus reparații de limbă în editor.
- Cele două antrenări pe CPU au avut 25.179 și 55.528 de situații de decizie. Au durat 18,56 și 42,12 secunde, excluzând generarea, citirea și execuția traseelor. Ambele au atins limita de 45 de iterații. Nu avem dovadă de convergență. Dicționarul de trăsături crește cu datele. Arhivele au [184.425](../../models/toolVSS/drawing-roles.zip) și [1.972.339](../../models/toolVSS/drawing-wording.zip) de octeți, cu 17.274 și 175.530 de coeficienți. Cititorul și editorul se distribuie separat.
- Qwen4 local a terminat comparația în 257,5 secunde. A văzut textul, lista publică a obiectelor și a opțiunilor, plus rezultatele propriilor apeluri. A primit instrucțiuni explicite de clarificare și oprire. Nu a furnizat planuri de antrenare sau note.

## Reproducere

Din rădăcina sop-wireVM cu sop-llm-dataset alături, în mediul Python al [pilotului](README.md). Pentru verificarea modelelor publicate sunt suficiente următoarele comenzi. Rularea locală folosește pachetul extins și păstrează riscurile de editare descrise mai sus.

```bash
source experiments/diagram_dialogue/env.sh
python "$DD/archive.py" restore
python "$DD/wording_archive.py" restore
python "$DD/wording_archive.py" verify
python "$DD/wording_examples.py"
```

Pentru a reproduce cele două antrenări cu același client și aceleași citiri arhivate, urmează comenzile de mai jos. A doua antrenare rescrie modelul local extins. Prima depune modelul în directorul de lucru. Păstrați originale cele două arhive din Git pentru verificarea rezultatelor publicate.

```bash
python "$DD/menu_audit.py"
python "$DD/wording_fit.py" original
python "$DD/wording_fit.py" varied
python "$DD/wording_audit.py"
python "$DD/wording_fit.py" train original
python "$DD/wording_fit.py" train varied
python "$DD/wording_eval.py"
```

La construcția inițială am folosit `python "$DD/wording_test.py"` pentru a fixa testul, apoi `python "$DD/client_variation.py"`, `python "$DD/wording_data.py"` și `python "$DD/wording_reference.py"` pentru client și reper. Scriptul de selecție a testului exclude mesajele din cache-ul disponibil la acel moment. Fișierul publicat cu amprentă fixă este sursa pentru reluări. Am verificat SVG-urile și verdictele după restaurare pentru ambele modele și reperul lexical, 128/128 identice pentru fiecare. Qwen4 a fost restaurat din jurnal, fără o nouă inferență.
