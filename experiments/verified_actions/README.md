Am antrenat toolVSS să aleagă între a cere o informație care lipsește și a face o căutare verificabilă.<br>
Pe 1.493 de cereri pentru servicii noi, întrebările repetate scad de la 19,0% la 6,4%. Rezolvările curate urcă de la 19,3% la 21,1%, cu un interval de încredere care include zero.<br>
Păstrăm modelul cu filtrul de conversație pentru cercetare. Transferul și naturalețea rămân insuficiente pentru lansare.

# De ce întreabă, ce face cu răspunsul și unde se oprește

[Protocol](protocol.md) · [Antrenare](training.json) · [Alegere pe dezvoltare](selection.json) · [Rezultate și intervale](results.json) · [Prima abatere și lectura oarbă](obstacles.json) · [Date, surse și licență](https://github.com/ml-circuits-research/sop-llm-dataset/blob/94adbe5d/dataset/toolVSS/VERIFIED-ACTIONS.md)

## Ce a primit efectiv omul

În dialogul 4_00100, replicile clientului de după întrebări sunt originale. Asistentul a ales singur întrebările. Redăm răspunsurile exact cum au fost afișate.

> **Client** Would you help me search for a bus?<br>
> **Asistent** Could you tell me the departure date?<br>
> **Client** I will leave March 2nd.<br>
> **Asistent** Could you tell me the to city?<br>
> **Client** I would like to go to Washington.<br>
> **Asistent** Could you tell me the from city?<br>
> **Client** I will be leaving Philly.<br>
> **Asistent** From station · 10th and Filbert<br>
> To station · Silver Spring Bus Stop<br>
> Departure time · 19:20<br>
> Price · 27

S-a executat FindBus cu 2019-03-02, Philadelphia și Washington. Informația vine din înregistrarea 4_00100@7 a aceleiași sesiuni. Operația este corectă. Întrebările sună nefiresc pentru că prezentarea comună folosește identificatorii interni ai câmpurilor. Prețul nu are unitate explicită. O rezolvare curată poate fi încă o conversație stângace.

În 2_00016 asistentul primește informațiile, apoi se oprește.

> **Client** Need to do something interesting on March 14th, can you help me regarding this?<br>
> **Asistent** Could you tell me the city?<br>
> **Client** I have interest in and around London<br>
> **Asistent** Could you tell me the event type?<br>
> **Client** I do like Songs<br>
> **Asistent** I’m sorry, I couldn’t complete that search.

## Rezultatul comparabil

Fiecare asistent primește deschiderea, propriile întrebări și numai răspunsurile corespunzătoare. Cel mult patru întrebări și o citire. O rezolvare curată cere o citire după divulgarea datelor, cu preferințele respectate, rezultat comunicat, fără recereri sau alte întrebări inutile. Acceptăm orice ofertă compatibilă din sesiune. O consultare greșită contează inclusiv când nu găsește nimic. O informație afișată după un apel nejustificat este contabilizată separat. Repetarea înseamnă cel puțin un câmp recerut, inclusiv într-o întrebare compusă.

| Politică pe aceleași 1.493 de cereri | Curate | Cu rezultat corect | Apel greșit | Rezultat nejustificat afișat | Repetare | Oprire spontană |
|---|---:|---:|---:|---:|---:|---:|
| Întreabă ce e obligatoriu | 257 | 316 | 520 | 205 | 526 | 7 |
| toolVSS anterior | 288 | 358 | 99 | 23 | 284 | 1.034 |
| Scor învățat | 315 | 374 | 57 | 22 | 96 | 1.062 |
| Scor și filtru inițial | 307 | 364 | 57 | 22 | 92 | 1.072 |

Scorul simplu față de toolVSS anterior aduce +1,81 puncte procentuale la rezolvările curate, IC 95% între −0,40 și +4,02. Apelurile greșite scad cu 2,81 puncte, IC între −4,22 și −1,34. Intervalele folosesc 10.000 de reeșantionări pereche de dialoguri în interiorul serviciilor. Ele descriu aceste servicii și această antrenare. În alt catalog rezultatele pot fi diferite.

| Verificare | Anterior | Scor | Scor și filtru |
|---|---:|---:|---:|
| Curate pe toate cele 2.785 de cereri eligibile | 1.136 | 1.192 | 1.183 |
| Curate pe cele 957 din servicii absente și la dezvoltare, cu deschidere nouă | 145 | 194 | 193 |
| Rezultate nejustificate afișate pe aceleași 957 | 9 | 18 | 18 |
| Activări de serviciu pe 5.000 de deschideri sociale SODA | 109 | 635 | 13 |

Pe cele 957, varianta filtrată câștigă 5,02 puncte la rezolvările curate, IC între +2,09 și +7,94. Dublarea numărului de rezultate nejustificate afișate pe acest subgrup cere prudență. Pe SODA, 13 sunt întrebări și zero sunt apeluri. Abținerea de la o căutare nu garantează o replică socială bună. Verificarea filtrului existent de apartenență la o sarcină este exploratorie, după observarea celor 635 de întrebări.

## Ce explică diferența

În cele 288 de cereri complete de la început, rezolvările curate scad de la 108 la 86. În cele 641 cu clarificări individuale cresc de la 110 la 123. Toate cele 123 utilizează replici originale. În 564 cu clarificări multiple cresc de la 70 la 106. Toate cele 106 au primit și răspunsuri scurte reconstruite de simulator. Se răspunde cu replica înregistrată numai la aceeași întrebare completă, altfel cu valorile solicitate sau cu o declarație de absență a preferinței. Simulatorul cunoaște actul structurat al asistentului. Nu dovedește că un om ar înțelege întrebarea afișată.

În 77 dintre cele 288 de cereri complete scorul a oprit o căutare deja disponibilă și verificabilă. În 558 din 1.205 cereri incomplete prima abatere este oprirea când exista o întrebare utilă. Disponibilitatea acelei întrebări nu garantează că pașii rămași ar fi reușit. Pe prefixe înregistrate, trecerea corectă de la întrebare la apel la primirea ultimului câmp a crescut de la 306 la 410 din 1.205. Acolo întrebările anterioare sunt date în formă structurată și pot identifica serviciul. Scorurile autonome din tabel nu au acest ajutor.

## Cum se antrenează

Din cele 16.142 de dialoguri SGD de antrenare, 10.518 permit reconstrucția primei citiri cu cel puțin un argument obligatoriu. Cele 21.698 de stări și 4.096 de controale SODA dau 25.182 de meniuri nevide și 139.611 alegeri, cu mai multe opțiuni pe poziție. Sunt 20.785 de întrebări utile și 9.733 de apeluri acceptate. Folosim adnotările SGD existente ca să reconstruim ce a spus omul și ce efect poate satisface cererea. Etichetele se calculează automat. Pentru întrebări măsurăm existența unui câmp obligatoriu necunoscut care poate fi divulgat. Pentru apeluri executăm efectiv consultarea. Învățăm efectul imediat. Niciun profesor LLM și nicio etichetă din arbitrajul de limbă.

Rămân trei propuneri de operație din sistemul existent, cu două moduri de atribuire a valorilor, opțiunea de a păstra doar argumentele obligatorii și întrebări despre un singur câmp. Scorul primește dovezi agregate și corespondența cu întrebările anterioare. Rețeaua are 41.857 de parametri, 12 treceri și un [fișier suplimentar](../../models/toolVSS/verified-actions.npz) de 159.986 de octeți. Primește rVSS și modelele existente de recunoaștere și asociere. Antrenarea scorului a durat 4,44 s pe CPU după construcția exemplelor. Dezvoltarea a ales pragul 0,50. Aceasta este dimensiunea și durata componentei noi.

Am identificat și corectat o eroare care amesteca rezultatele din sesiuni diferite, inclusiv la serviciile bancare simulate. [Prima măsurare](initial/results.json) este invalidată. Am refăcut etichetele, antrenarea, selecția și evaluarea. Verificăm sursa fiecărui rând și toate restricțiile explicite neimplicite în apel. Un tabel izolat este incomplet, deci poate întoarce zero rezultate la un apel greșit care într-un serviciu real ar livra informații greșite.

Dintre 4.201 dialoguri de test, 2.785 sunt eligibile. Excludem tranzacții, cereri mixte, răspunsuri parțiale și situații fără un rezultat reproductibil. Cele 1.493 au servicii absente din train, deschideri absente din replicile de antrenare și exclud pilotul Flights_4. Niciun caz eligibil nu cere explicit un câmp anume din rezultat în adnotările folosite aici. Rezolvarea măsoară prima ofertă comunicată. Alegerea informației specifice, continuarea după rezultat, corecțiile și schimbarea obiectivului rămân de verificat. Un furnizor diferit care oferă aceeași funcție poate fi penalizat de simulator. Arhiva fusese inspectată anterior.

## Testul cu descrierile publice

[Dezvoltare](contracts-dev.json) · [Test](contracts-test.json) · [Ponderi și cost](contracts-fit.json)

Adăugarea directă a potrivirilor dintre cuvintele din circuite și descrierile contractelor permite 300 de rezolvări curate din 677 la dezvoltare față de 293 cu scorul simplu și 219 cu descrierile permutate. Pe 1.493 de cereri, obținem 343, 315 și 215. Pe cele 957 de cereri din servicii nefolosite în dezvoltare, obținem 149, 194 și 94. Pierderea față de scorul simplu este de 4,70 puncte, IC între −6,90 și −2,51. Pe toate serviciile avem 1.176 față de 1.192. Legătura cu descrierea influențează alegerea, dar rezultatele nu susțin înlocuirea modelului. Nu am căutat alte praguri.

## Cum sună dialogul

Qwen4 local a citit două variante în ambele ordini, fără nume și fără răspunsul corect. În pilot a preferat stabil politica existentă de 9 ori și reconfirmarea de 4 ori. În 19 din 32 verdictul s-a schimbat. În testul nou, din 64 de perechi a preferat stabil scorul simplu de 15 ori și politica veche de 11 ori, cu 10 egalități și 28 de verdicte instabile. Dintre 20 de transcrieri cu recereri dovedite, în 13 nu a marcat repetarea ca primă problemă în nicio ordine. Judecătorul poate indica o altă problemă mai devreme. Nu folosim voturile pentru antrenare sau ca dovadă de fluență.

## Reproducere

Cu cele două depozite alăturate și mediul Python instalat, verificarea arhivei compară amprentele, sursa fiecărei oferte și totalurile. Nu necesită server de limbă.

```bash
source experiments/verified_actions/env.sh
python "$D/action_archive.py" --verify
```

Pentru regenerarea din surse sunt necesare [dependențele pilotului](../service_dialogues/README.md), arhiva SGD, circuitele SODA, modelele anterioare de cercetare, inclusiv ponderi intermediare din external-data, și un server Qwen4 local pentru cele două comenzi de lectură. Publicarea refuză modificarea unor date deja înghețate. Folosiți o copie separată pentru o nouă execuție.

```bash
source experiments/verified_actions/env.sh
python "$D/episodes.py"
python "$D/context.py"
python "$D/examples.py"
python "$D/fit_effects.py"
python "$D/dialogues.py" dev
python "$D/verify_dialogues.py"
python "$D/dialogues.py" test
python "$D/transfer_metrics.py"
python "$D/listen.py"
python "$D/compare_dialogues.py"
python "$D/obstacles.py"
python -c 'from fit_effects import fit; fit(True)'
python "$D/contract_transfer.py"
python "$D/action_archive.py"
```
