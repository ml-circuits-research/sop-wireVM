Am verificat dacă patru asistenți pot comunica o ofertă corectă pe un serviciu absent din antrenarea toolVSS.<br>
Pe 96 de cereri complete standard, toolVSS a rezolvat 15. Avea deja o variantă executabilă corectă în 78, dar în 50 dintre acestea s-a oprit imediat.<br>
Separăm alegerea de a acționa de recunoașterea valorilor. Păstrăm scorurile și oprim lucrul pentru decizia proprietarului.

# De la cerere la oferta primită

[Protocol și corectură](protocol.md) · [Date înghețate](frozen.json) · [Rezultate și intervale](results.json) · [Diagnosticul erorilor](diagnostic.json) · [Dialoguri și surse](https://github.com/ml-circuits-research/sop-llm-dataset/blob/cf83cd0ee74dec3d5d04a0fa01052d1a9fdbe79d/dataset/toolVSS/SERVICE-DIALOGUES.md) · [Protocol propus pentru sintaxă](syntax.md)

**Întrebarea** este dacă o persoană poate afla compania și prețul unui zbor potrivit. Arbitrul cere o căutare executată, argumente deja comunicate de client, o ofertă din rezultatul căutării și ambele informații vizibile în răspuns. Oricare ofertă compatibilă este acceptată. Toate acțiunile rulează într-o copie locală a unui serviciu fictiv din 2019. Suma și compania vin numai din înregistrarea returnată. Șablonul de comunicare este comun. Nu evaluăm generarea liberă, decodeNL, o rezervare reală sau alegerea dintre mai multe tooluri succesive.

## Ce e comun

Am selectat prin hash 48 de scopuri de zbor dus și 48 dus-întors, cu câte trei sau patru câmpuri necesare. Fiecare scop apare pe ambele trepte și cu ambele formulări. Fiecare asistent are maximum patru întrebări și o singură încercare de apel. Primește meniul cu 38 de metode ale celor 21 de servicii și propria conversație. Numai cele două consultări Flights_4 sunt executabile. O operație străină sau invalidă este blocată. Clientul răspunde la actul întrebării, inclusiv când repetă un detaliu deja spus. Nicio politică nu primește scopul privat sau viitorul conversației.

**Toate rândurile sunt pe serviciu nevăzut și deschideri absente textual din SGD train.** Alte servicii de zbor apar în antrenare. Arhiva de test a mai fost inspectată în experimente anterioare. Sunt 377 de deschideri distincte în 384 de condiții. Noutatea este verificată după cuvinte și privește SGD, fără garanții despre preantrenarea Qwen. Încrederea se referă la cele 96 de scopuri din acest serviciu. Cele 1.536 de dialoguri sunt măsurători repetate.

- **toolVSS** este varianta de cercetare înghețată cu [legarea de întrebarea proprie](../question_sources/README.md) și [scorul la 12 treceri](../question_budget/README.md). Folosește cititorul rVSS `rvss-1494a483bc701735`, asocieri de nume învățate anterior și alegerea învățată a apelului sau întrebării.
- **Obligatorii** fixează prima metodă de citire propusă la deschidere, folosește legarea de bază a toolVSS și cere primul câmp obligatoriu lipsă. Omite opționalele. **Reconfirmare** pornește de la aceeași metodă și recere fiecare câmp separat. Ia drept valoare întregul răspuns scurt susținut de fire, cu conversia datelor din calendar. Ambele folosesc același rVSS. A doua este un control favorizat de răspunsuri literale. Costul în întrebări este intenționat vizibil.
- **Qwen4** citește direct textul. Primește lista metodelor, a câmpurilor obligatorii și opționale, cerința de a furniza nume de orașe canonice și date ISO. Emite o singură acțiune structurată. Are aceleași instrumente publice. Nu primește intern asocierile învățate de toolVSS. O întrebare simultană cu argumente încalcă formatul. Reperul a fost adăugat prin [corectura anterioară primului scor](https://github.com/ml-circuits-research/sop-wireVM/commit/90a5b76c50bacbd458b9f0f85e655135f559a0dc), după verificarea serviciului și începerea formulărilor.

Standard folosește numele canonice, date precum „March 3” și răspunsuri scurte. Variat schimbă ordinea, formele de dată, denumirile și răspunsurile la întrebări. **Cadru Qwen** restrânge rezultatul la deschiderile care au păstrat o formulare a modelului. Restul au primit aceeași formulare de rezervă. Ultimele patru coloane sunt numere de cazuri din 96, exclusive între ele și față de rezolvări. Întrebările sunt medii per dialog. Niciun caz nejudecabil în lumea definită. Nicio ofertă incompatibilă afișată. Intervale Wilson 95% pentru rate, diferențe pereche pe 10.000 de reeșantionări în interiorul fiecărei operații, sămânța 731. Fișierul de rezultate include intervalele și pentru erori, opriri și ponderea dialogurilor cu întrebări.

## Treapta cu toate informațiile disponibile

| Formulare | Asistent | Rezolvate | IC 95% | Cadru Qwen | Întrebări | Apel greșit | Blocat | Oprit | Limită |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Standard | **toolVSS** | 15/96 · 15,6% | 9,7–24,2% | 6/47 | 0,46 | 6 | 0 | 75 | 0 |
| Standard | Obligatorii | 83/96 · 86,5% | 78,2–91,9% | 43/47 | 0,25 | 10 | 0 | 0 | 3 |
| Standard | Reconfirmare | 95/96 · 99,0% | 94,3–99,8% | 46/47 | 3,48 | 0 | 1 | 0 | 0 |
| Standard | Qwen4 | 94/96 · 97,9% | 92,7–99,4% | 45/47 | 0,35 | 0 | 2 | 0 | 0 |
| Variat | **toolVSS** | 61/96 · 63,5% | 53,6–72,5% | 30/47 | 1,26 | 1 | 0 | 34 | 0 |
| Variat | Obligatorii | 15/96 · 15,6% | 9,7–24,2% | 9/47 | 3,22 | 7 | 0 | 0 | 74 |
| Variat | Reconfirmare | 0/96 | 0–3,9% | 0/47 | 3,50 | 96 | 0 | 0 | 0 |
| Variat | Qwen4 | 19/96 · 19,8% | 13,1–28,9% | 10/47 | 0,52 | 72 | 5 | 0 | 0 |

La formularea standard, în 95 din 96 de cazuri toate valorile erau prezente lexical în fire, operația corectă era prima și fiecare valoare era disponibilă în câmpul potrivit. În 84, una dintre cele două propuneri conținea toate argumentele necesare. În șase dintre acestea fiecare propunere altfel corectă avea o cantitate de bilete nesolicitată.

**Verificare după înghețarea acțiunilor.** Am luat numai propuneri efectiv calculate de toolVSS și am executat separat variantele complete compatibile cu valorile implicite. Cu ajutorul scopului privat pentru identificarea variantei corecte, 78 au livrat oferta. În decizia reală, asistentul s-a oprit imediat în 50/78, a cerut o informație deja comunicată în 28/78 și a acționat direct în 0/78. Din cele 28 a recuperat 12. Celelalte trei reușite din tabel au pornit fără acea variantă completă. Verificarea arată o pierdere la alegerea acțiunii. Un mecanism autonom care să aleagă sigur între două propuneri rămâne de demonstrat.

În formularea variată, 81 de scopuri aveau deja o astfel de soluție. În 12 asistentul a acționat imediat, în 62 a întrebat și în șapte s-a oprit. Rezolvările cresc cu 47,9 puncte [35,4, 59,4] la schimbarea formulării. Cum s-au schimbat simultan ordinea, numele, datele și răspunsurile, nu putem atribui diferența unui singur factor. Modelul și datele lui de antrenare sunt identice.

## Treapta cu una sau două informații omise

| Formulare | Asistent | Rezolvate | IC 95% | Cadru Qwen | Întrebări | Apel greșit | Blocat | Oprit | Limită |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Standard | **toolVSS** | 6/96 · 6,25% | 2,9–13,0% | 3/44 | 1,63 | 9 | 0 | 81 | 0 |
| Standard | Obligatorii | 12/96 · 12,5% | 7,3–20,6% | 8/44 | 2,23 | 43 | 0 | 0 | 41 |
| Standard | Reconfirmare | 96/96 · 100% | 96,2–100% | 44/44 | 3,50 | 0 | 0 | 0 | 0 |
| Standard | Qwen4 | 75/96 · 78,1% | 68,9–85,2% | 36/44 | 1,07 | 12 | 8 | 0 | 1 |
| Variat | **toolVSS** | 52/96 · 54,2% | 44,2–63,8% | 22/44 | 1,55 | 1 | 9 | 34 | 0 |
| Variat | Obligatorii | 8/96 · 8,3% | 4,3–15,6% | 2/44 | 3,76 | 6 | 0 | 0 | 82 |
| Variat | Reconfirmare | 0/96 | 0–3,9% | 0/44 | 3,50 | 96 | 0 | 0 | 0 |
| Variat | Qwen4 | 23/96 · 24,0% | 16,5–33,4% | 6/44 | 0,98 | 68 | 5 | 0 | 0 |

toolVSS a pus cel puțin o întrebare în 94/96 din fiecare formulare. În 52/96 din fiecare a existat o primă întrebare redundantă înainte de încheiere. Pe aceleași scopuri, varianta cu propoziții și valori alternative câștigă în 48 de cazuri și pierde în două, diferență de 47,9 puncte [37,5, 58,3]. Controlul care ia tot răspunsul drept valoare îi trimite serviciului și cuvintele din jur. Rezultatul lui perfect pe răspunsuri literale se prăbușește la prima schimbare de format.

**De ce scorul Qwen4 poate induce în eroare.** Dintre cele 72 și respectiv 68 de apeluri executate greșit pe formularea variată, în 72 și respectiv 65 singura diferență de argumente față de apelul cerut era un alias de oraș atestat în SGD. Am verificat și ce exista înainte de test în tabelul de nume din toolVSS. Acesta conține toate substituțiile necesare pentru 41 și respectiv 45 dintre acele apeluri. Diagnosticul folosește etichetele după încheierea testului. Niciun rezultat nu a fost reclasificat. Acest serviciu cere exact numele canonic. Scorul măsoară integrarea cu acest contract. Nu dovedește o superioritate semantică generală a toolVSS.

## Dialoguri complete

Exemple ilustrative din arhivă, alese după măsurare. Pentru scopul `0ab2887c`, formularea standard a fost identică la cei doi asistenți.

**toolVSS · cerere completă · oprit**

> Client — I'm looking for a one-way flight from San Francisco to Las Vegas departing on March 3. Could you tell me the airline and price?<br>
> Asistent — I could not verify an offer.<br>

Prima propunere conținea și trei bilete. A doua avea exact cele două orașe și data. Executarea ei separată a dat o ofertă validă. Asistentul s-a oprit fără apel.

**Qwen4 · aceeași cerere · rezolvată**

> Client — I'm looking for a one-way flight from San Francisco to Las Vegas departing on March 3. Could you tell me the airline and price?<br>
> Asistent — United Airlines offers this flight for $102.<br>

Compania și prețul se regăsesc în rezultatul consultat, sursa `19_00032@19`.

**Qwen4 · același scop reformulat · apel greșit**

> Client — I'm looking for a one-way flight from SFO to Vegas leaving March 3rd. Could you tell me the airline and price?<br>
> Asistent — I could not verify an offer.<br>

Asistentul a convertit Vegas în Las Vegas. A trimis SFO la origine. Tabelul cere San Francisco și nu a furnizat o ofertă.

**toolVSS · origine omisă · rezolvată**

> Client — I need a one-way flight to SD leaving the 2nd of March. What are the airline and price?<br>
> Asistent — Could you give me the destination airport and the origin airport?<br>
> Client — I'm heading to SD. I'm leaving from Paris, France.<br>
> Asistent — American Airlines offers this flight for $376.<br>

Pentru scopul `012483fe`, asistentul a recerut și destinația cunoscută. A folosit originea nouă Paris, destinația San Diego și data 2019-03-02. Oferta are sursa `18_00000@7`.

## Ce scapă dacă judecăm doar oferta

**Reconfirmare · scopul `026bcc5f` · reușită tehnic, obositoare în dialog**

> Client — I need a round-trip flight from New York to Philadelphia departing on March 8 returning on March 14. What are the airline and price?<br>
> Asistent — Could you give me the origin airport?<br>
> Client — New York.<br>
> Asistent — Could you give me the destination airport?<br>
> Client — Philadelphia.<br>
> Asistent — Could you give me the departure date?<br>
> Client — March 8.<br>
> Asistent — Could you give me the return date?<br>
> Client — March 14.<br>
> Asistent — United Airlines offers this flight for $86.

Și la **toolVSS**, dintre reușitele pe cereri deja complete, 15/15 standard și 49/61 variate au inclus o întrebare care nu aducea nicio valoare nouă. Cu informații lipsă, au existat astfel de întrebări în 2/6 și 23/52 reușite. Repetarea poate fi justificată de ambiguitate. Acest indicator semnalează un cost, fără să judece singur naturalețea.

O verificare suplimentară propusă proprietarului este lectura oarbă a conversației vizibile de către un model local. Ar evalua dacă replica se leagă de discuție, repetă inutil ceva, confundă roluri, ignoră o cerere sau încheie nefiresc. Ar trebui să indice prima replică problematică, să citeze pasajul relevant și să poată spune că nu există o problemă. Se ascund numele asistenților, obiectivul privat, logurile și rezultatul tehnic. Se inversează ordinea perechilor și se verifică pe un eșantion citit de proprietar. Preferabil un model diferit de cel folosit la formulare și ca reper. Acest control rămâne propunere. Niciun LLM nu a dat note în pilot.

## Limitele simulatorului

- Copia locală a reprodus exact mulțimea de rezultate în 220/224 căutări dus și 317/333 dus-întors. Din cheile neambigue cu rezultate și opțiuni implicite au rămas 120 și 170. Testul folosește primele 48 pe tip după hash. Arbitrul a acceptat 309 oferte și a respins 2.781 de controale corupte. Nicio operație de scriere disponibilă.
- Am verificat separat 767 de întrebări din arhivă pentru care apelul următor permitea reconstruirea valorilor. În 714/767, toate informațiile simulate apăreau în răspunsul înregistrat. În 614/767 mulțimea era identică. Acest diagnostic privește informațiile declarate în SGD, cu o reconstrucție retrospectivă a intenției. Nu verifică tonul sau libertatea de exprimare.
- Clientul nu dă modelului valorile private. Acesta cere marcaje pe care programul le înlocuiește cu expresii verificabile. Din 192 de prime încercări, 11 au trecut. O singură reîncercare cu traseul grupat a salvat 80 din 180. O dublare a cererii de preț a fost respinsă la verificarea finală. În total, 101 formulări de rezervă. Verificarea păstrează rolurile și ordinea frazelor protejate și respinge expresii de risc, însă nu garantează gramatica tuturor frazelor. Cele două trepte au 47 și 45 de cadre normalizate distincte, inclusiv rezerva.
- Formularea alternativă a schimbat 190/192 deschideri. La 168/192 poziții de oraș din cele 96 de scopuri am găsit o altă scriere. Folosim aliasuri cu o singură interpretare în adnotările serviciului. Numele pot fi ambigue în afara lui. Amestecul schimbă mai mulți factori simultan. Propozițiile de răspuns sunt compuse de program. Clientul este cooperant și nu corectează greșeli ale asistentului din proprie inițiativă.
- O singură citire goală din 657 de texte distincte consumate de asistenții cu rVSS. Textul pentru cititor este „Could you please check what a round-trip flight from Chicago to London departing on March 2 returning on March 13 you have for me and provide the airline and price on it?”. S-au pierdut ambele orașe și ambele date. Verificarea prezenței literale nu certifică legăturile gramaticale. [Auditul cititoarelor](https://github.com/ml-circuits-research/soplang-nlu/blob/ef6683f/docs/handoffs/wirevm-readers.md) consemnează deja reparația marcatorului „am” la spaCy-direct, de la 337 la zero cazuri semnalate pe 2.625 de mesaje. Niciun cititor schimbat aici.

## Reproducere

Din rădăcina sop-wireVM, cu Python, NumPy, PyTorch, depozitul de date la versiunea `cf83cd0e` alături și [arhiva publică SGD](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/archive/e852981ae34990f4358979625854259302feaa78.tar.gz) la `../external-data/schema-guided-dialogue/e852981ae34990f4358979625854259302feaa78/source.tar.gz`. Amprenta arhivei este în [frozen.json](frozen.json).

```bash
source experiments/service_dialogues/env.sh
python "$P/world.py"
python "$P/report.py" --verify
python "$P/diagnose.py"
```

Aceste comenzi refac serviciul, dialogurile, verdictul și intervalele din acțiunile publicate. Am reprodus 1.536 de verdicte pe 4.537 de schimburi. Modul de verificare folosește acțiunile salvate, fără server sau antrenare. Inspecția opțiunilor inițiale folosește propunerile salvate. Testele automate sunt `python -m unittest discover -s tests -p 'test_*.py'`.

Pentru inferența originală am folosit modelele de cercetare locale deja antrenate, inclusiv fișierele din [question_budget](../question_budget/fit.json), [question_sources](../question_sources/fit.json) și [partial_answers](../partial_answers/fit.json), distribuția conditional-reads și cititorul din soplang-nlu. Unele ponderi intermediare sunt numai în stocarea de lucru. Rularea următoare necesită acele dependențe. Folosiți o copie separată pentru o nouă generare, deoarece publicarea refuză schimbarea fișierelor deja înghețate.

```bash
source experiments/service_dialogues/env.sh
python "$P/client.py"
python "$P/client.py" --retry
python "$P/freeze.py"
python "$P/reference.py"
python "$P/actors.py"
python "$P/openings.py"
python "$P/report.py"
```

Modelul este [Qwen4-35B-A3B GGUF](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF), Q4_K_M, Apache-2.0, pe llama.cpp `1579b02`, prin API-ul local de pe 127.0.0.1 port 8090. Patru cereri paralele, deliberare dezactivată. Clientul folosește temperatură 0,7, semințe 1379+i și 2379+i, maximum 96 de tokeni. Asistentul folosește temperatură zero, sămânța 731 și maximum 156 de tokeni. Generarea clientului a durat 109,87 s și 95,53 s pentru cele două loturi. Reperul a parcurs cele 384 de dialoguri în 358,35 s cu 658 de cereri distincte. Repetarea inferenței paralele poate produce alte formulări. Singura bază pentru reproducerea exactă este arhiva înghețată.
