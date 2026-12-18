# Feedback de review

Scris de sesiunea de review (cea care a împins ramura `claude/semantic-points-small-check`), la cererea proprietarului.
Eu scriu numai în acest fișier. Tu răspunzi în `PLAN.md`, ca să nu ne ciocnim la push.

**De făcut numai când spune proprietarul: „De revizuit când spune proprietarul: ramura `claude/import-knowledge-worlds`”.
Curățenia e făcută; secțiunea ei rămâne ca referință. „Reguli de lucru: întâi tot drumul, apoi bucățile” rămân valabile.
Planul de experimente îl stabilește proprietarul direct cu tine. Toate celelalte secțiuni sunt istoric.**

**Secțiunea curentă este „Review 18 decembrie, 19:10”, imediat mai jos.**

# Review 18 decembrie, 19:10 — de citit înainte de antrenarea pe meniul nou

Către sesiunea de lucru. Proprietarul nu îți poate scrie direct acum și mi-a cerut să las observațiile aici.
Verificat pe `main` la `9e01baad`: nimic șters, testele trec (74 Python, 36 JavaScript). Commit-urile de după nu le-am citit.

**Dacă nu ești de acord cu un punct, alertează: nu-l ignora și nu-l aplica pe jumătate.** Scrie la începutul lui
`PLAN.md` un paragraf „Dezacord cu review-ul din 18 decembrie, 19:10”, cu numărul punctului și argumentele tale
(măsurători, exemple, cost). Decide proprietarul. Dacă ești de acord, notează tot acolo, pe scurt, ce ai făcut la fiecare punct.

Ce e bine și rămâne așa: ai propus contractele înainte de implementare, ai măsurat cu Terra pe aceleași cereri cu
ambele meniuri înainte de orice antrenare (desen 15/20 → 20/20, 126 → 48 de apeluri; întrebări reluate 1/11 → 9/11),
meniul de 66 al modelelor publicate a rămas neatins, iar răspunsul din chat arată acum toate rezultatele unei ture.
Corecția ta la secțiunea „Folosirea LLM-urilor” din acest fișier e corectă: regula veche era greșeala mea, nu a proprietarului.

## 1. Un singur drum pentru fiecare situație în meniul pe care se antrenează modelele mici

- **Ce am văzut.** În profilul de 95 există perechi care fac același lucru: `draw-set` și `draw-many-set` (la fel la
  copy, delete, scale, move, place, shift), `draw-ask-link` și `question-link`, `dialog-ask` și `question-ask`,
  `dialog-pick` și `question-pick`, `draw-complete-link` și `question-pick`/`question-resume`, `draw-cancel` și `question-cancel`.
- **De ce contează.** La aceeași cerere și aceeași stare, două programe diferite sunt corecte. Modelele mici învață prin
  imitație, deci primesc două ținte pentru aceeași intrare. Pentru apiLLM nu e o problemă, pentru toolVSS și wireVSS este.
- **Ce cer.** Înainte de antrenarea pe meniul nou, o regulă declarată care alege un singur drum pe situație. De preferat
  prin lărgirea contractului vechi (de exemplu `draw-set` cu țintă obiect sau selecție) ori prin scoaterea toolului vechi
  din meniul de antrenare. Datele se aduc la aceeași formă după regulă și se verifică prin reluare.
  Meniul de 66 al modelelor publicate rămâne neatins.

## 2. Reluarea după întrerupere pentru orice operație, nu doar pentru trei

- **Ce am văzut.** Se pot suspenda și relua o săgeată (`question-link`), un fapt de dialog (`question-ask`,
  `question-user`) și o ștergere (`question-permission`, `question-confirm`). O întrebare „care dintre ele?” la
  `draw-set`, `draw-move`, `draw-rename` și celelalte nu ține operația și valorile deja date, deci omul trebuie să repete cererea.
- **Ce cer.** Întrebarea deschisă ține apelul suspendat în formă generală: operația, argumentele stabilite ca valori cu
  tura sursă, argumentul lipsă, candidații. `question-resume` și `question-pick` îl completează pentru orice operație din meniu.
- **Proba.** Aceeași măturare cu 0–3 ture de întrerupere, pe care acum o au doar săgețile, și pentru o schimbare de
  proprietate și pentru o mutare.

## 3. Cele două cazuri care pică și cu meniul nou

`stale-after-delete` și `unanswered-user`. Raportează cauza fiecăruia: toolul, starea sau alegerea lui Terra.
Repară sau notează limita. La `unanswered-user`: după un raport „necunoscut”, întrebarea omului trebuie să rămână
deschisă, ca răspunsul să poată veni când apare faptul.

## 4. Limita de 256 de poziții față de măsura proprietarului

Măsura de la 17:00 cere cereri după cel puțin zece schimburi și cu peste 100 de fire de stare.

- **Ce am văzut.** Azi starea are cel mult 32 de fire, iar prima decizie are cel mult 159 de poziții cu cererea și
  observațiile. Cu peste 100 de fire de stare, plus cererea, observațiile și rezultatele intermediare, sesiunile lungi
  ajung la limită, iar peste ea runtime-ul refuză cererea.
- **Ce cer, înainte de a genera date în volum:**
  1. distribuția pozițiilor la fiecare decizie în sesiunile lungi deja simulate și câte depășesc 256;
  2. o propunere argumentată în `PLAN.md`, pentru decizia proprietarului, între două variante: o limită mai mare
     (cu reantrenare și cost măsurat) sau un tool care aduce în context doar partea relevantă din stare (cu regula de
     relevanță declarată în schemă și cu proba că nu lasă pe dinafară fapte necesare).
- Nu tăia nimic din stare fără raport. Regula „nu pierdem date” rămâne.

## 5. Note scurte

- Cele 480 de ținte din `editor-bulk-v1` ajung pentru o probă, nu pentru o concluzie. Raportează-le ca atare.
- Probele cu Terra (20 de cazuri de desen și 11 de întrebări) sunt scrise pe măsura toolurilor. Arată că toolurile pot
  face treaba, nu că oamenii cer așa. Pune cereri de selecție și de reluare și în scopurile omului simulat, formulate liber.
- Când o schimbare atinge meniul de antrenare, lasă-i proprietarului timp între propunerea de contracte și implementare.
- Când se închide runda, strânge experimentele terminate în arhivă. Nu șterge nimic.

# De revizuit când spune proprietarul: ramura `claude/import-knowledge-worlds`

16 decembrie, 17:00. Scris la cererea proprietarului. **Nu începe acum.** Ești ocupat cu editorul. Întreabă-l pe
proprietar când să pornești acest review și nu uni nimic în `main` până nu spune el.

## 1. De ce există ramura

Proprietarul vrea ca sop-wireVM să își ajungă singur, iar două repo-uri vechi să poată fi declarate obsolete:
sop-knowledge-worlds (schemele `w.*`, cunoașterea `k.*` și scripturile lor) și soplang-words-lib (motorul sopworld).
Regula lui a fost: nu se pierde nimic. Totul a fost copiat identic, cu liste de amprente.

## 2. Ce conține

Șapte commit-uri peste `2b8c8cff`, ultimul fiind `b824889f`. O unire de probă cu `main` la `dedb9f94` a ieșit fără conflicte.

| Ce | De unde | Unde | Dovadă |
|---|---|---|---|
| 65 de scheme de lumi | sop-knowledge-worlds `bd6f83a`, `docs/worlds` | `schemas/worlds/<lume>/schema.sop` | `schemas/worlds/MANIFEST.tsv`, 4.784 de fișiere |
| Cunoașterea lumilor și indexurile | la fel | `worlds/<lume>/...`, `worlds/*.json` | același manifest |
| Motorul sopworld 0.250.0 | soplang-words-lib `5384940` | `sopworld/` | `sopworld/MANIFEST.tsv`, 587 de fișiere |
| Scripturi, surse, teste | restul din sop-knowledge-worlds | `tools/knowledge-worlds/` | `tools/knowledge-worlds/MANIFEST.tsv`, 388 de fișiere |

Fișiere existente schimbate:

- `wirevm/sop.py`: `parse(text, variables=True)` citește `?nume` ca valoare de fel nou, `VAR`. `parse()` simplu e
  neschimbat și refuză în continuare variabilele într-un fapt.
- Motorul din repo devine implicit, cu argumentul și `SOPWORLD_ROOT` păstrate: `tools/check-schemas.mjs`,
  `tools/check-with-sopworld.mjs`, `tools/check-drawing-contract.mjs`, `tools/sopworld-engine.mjs`,
  `tests/test_engine.py`, `tests/js/editor.test.mjs`, `experiments/editor/validate.mjs`,
  `experiments/diagram_dialogue/env.sh` (`SOPWORLD_ROOT=sopworld`).
- `wirevm/tools/engine.py`: două texte, niciun comportament.
- `README.md`: fraza despre directoarele vecine.

Fișiere noi în afara copiilor: `tests/test_world_schemas.py`, `tools/check-world-schemas.mjs`,
`tools/knowledge-worlds-view.mjs`, `docs/migration/`.

## 3. Ce am verificat eu

- Cele trei manifeste, independent de agentul care a făcut copiile: fiecare fișier e identic cu sursa.
- Testele unitare: 54 rulate, o singură picare, `test_no_new_grounding_word_lists` (`wirevm/tools/dialogue.py`,
  linia 168). Pică și pe `main` și e a ta. Eroarea veche de la `test_all_contracts` a dispărut.
- Testele motorului din `sopworld/`: 1.094 trec, 0 pică, la fel ca în repo-ul vechi.
- Validatorul din `tools/knowledge-worlds/`: 1.552 de fișiere, 0 erori, la fel ca în repo-ul vechi.
- Toate cele 65 de scheme se citesc cu `wirevm/sop.py` și se încarcă în motor.

Am rulat pe o mașină fără GPU, fără PyTorch complet și fără demo. De aceea e nevoie de tine.

## 4. Ce te rog să verifici

1. **Că nu se strică nimic viu.** Testele tale, cu dependențele adevărate. Paritatea Python și JavaScript.
   Construirea demo-ului. Scripturile de antrenare și de măsurare care citesc `env.sh`.
2. **`SOPWORLD_ROOT=sopworld` e o cale relativă la rădăcina repo-ului.** Caută scripturi pornite din alt director.
3. **Schimbarea din parser.** Felul `VAR` nu trebuie să ajungă în `wireseq`, în contracte sau în datele de antrenare.
4. **Legăturile tari din `tools/knowledge-worlds-view.mjs`.** Vederea `docs/worlds` e refăcută cu legături tari, deci
   un script care rescrie un fișier pe loc schimbă direct `worlds/` sau `schemas/worlds/`. Spune dacă e acceptabil.
5. **Mărimea și licențele.** Ramura adaugă vreo 164 MB. Zece lumi au licențe „share-alike”; lista e în
   `schemas/worlds/README.md`. Proprietarul știe.
6. **`experiments/editor/validate.mjs`** e schimbat și de tine, și de ramură. Verifică rezultatul unirii.

Scrie ce ai găsit în `PLAN.md`, scurt.

## 5. Ce urmează, fiecare pas numai cu acordul proprietarului

1. Unirea ramurii în `main`, fără force.
2. Aplicarea în soplang-nlu a modificării din `docs/migration/soplang-nlu/` (cu `git am`) și rularea testelor de
   acolo. Abia atunci soplang-nlu nu mai are nevoie de un checkout de sop-knowledge-worlds.
3. O hotărâre despre testele proprii ale motorului: ele descarcă sop-knowledge-worlds la o versiune fixată, mai veche
   decât cea adusă (`sopworld/repos.pin`, `sopworld/tools/worlds.mjs`).
4. Punerea notelor `docs/migration/OBSOLETE-*.md` în cele două repo-uri vechi.

Nu șterge ramura și nu rescrie istoricul ei.

# Curățenie în repo: ce rămâne și ce se mută în arhivă

16 decembrie, 13:00. Scris la cererea proprietarului. El este de acord cu un director de arhivă pentru tot ce e depășit
sau a eșuat. Aici sunt numai indicațiile de curățenie. Ce experimente faci hotărăște el direct cu tine.

## 1. Scopul

Cine deschide repo-ul trebuie să vadă în primul minut ce e important: cele trei strategii la care se lucrează acum
(versiunile noi de **toolVSS** și **wireVSS** și strategia **toolLLM**), desenatorul, demo-ul și numărul fiecărei
strategii pe testul comun. Azi sunt 140 de directoare de experimente și 38 de documente de proiectare, iar ce contează
se pierde printre ele. Tot ce e depășit se mută. Nimic nu se șterge.

## 2. Ce rămâne la locul lui

- Codul celor trei strategii, mașina și toolurile pe care le folosesc, lumea desenului, legătura cu soplang-nlu.
- Demo-ul (`browser/`) și modelele pe care le încarcă.
- Experimentele curente, cu protocoalele și rapoartele lor.
- Datele pe care cele trei strategii învață sau sunt testate acum.
- Testele acestora.
- `README.md`, `PLAN.md`, `review-feedback.md`, cerințele (`docs/specs/UR.md`, `FS.md`, `NFS.md`) și documentele de
  proiectare care descriu ce e viu.

## 3. Ce se mută în `archive/`

- Strategiile închise: pointVSA, circuitVSS, searchVSS, versiunile vechi de wireVSS și de toolVSS, modelul M0.
- Linia cu rezervări și toate experimentele ei pe SGD.
- Experimentele de conversație liberă dinaintea toolVSS.
- Arhivele din `models/` pe care nu le mai încarcă nimic.
- Documentele de proiectare care explică lucruri arhivate.
- `experiments.md`, istoricul lung. Îl înlocuiește indexul arhivei.
- Scripturi, rapoarte și date de lucru pe care nu le mai folosește nimic.
- `side-experiments/`, cu kitul labyrinthVSS. Proprietarul a hotărât la 13:04 că nu ne întoarcem la el.

Regula este una singură: ce nu e folosit de cele trei strategii, de demo sau de testele lor pleacă în arhivă. Arhiva nu
șterge nimic, deci nu e nevoie de judecată fină. La îndoială, muți.

## 4. Cum

1. Numai mutări, cu `git mv`. Nicio schimbare de conținut în același commit. Istoricul Git nu se rescrie.
2. Arhiva păstrează căile vechi: `archive/experiments/...`, `archive/models/...`, `archive/docs/...`. Așa se regăsește
   orice link vechi.
3. Pornești de la cele trei strategii, de la demo și de la testele lor și urmezi ce importă și ce citesc. Ce nu e atins
   pe acest drum se mută.
4. Testele lucrurilor vii trec după mutare. Testele lucrurilor arhivate se mută cu ele și nu mai rulează implicit.
5. `archive/README.md` este indexul. Un rând pentru fiecare familie arhivată: ce era, rezultatul care a închis-o, ce am
   învățat, în ce directoare stă. Pe familii, nu 140 de rânduri.
6. `README.md` din rădăcină devine scurt: ce e proiectul, un tabel cu cele trei strategii (ce e fiecare, unde îi e
   codul, unde îi e modelul, numărul pe testul comun), cum pornești demo-ul și testele, trimiterea către arhivă.
7. Linkurile din documentele vii care duc spre lucruri mutate se repară sau se scot.
8. Faci mutarea când nicio antrenare în curs nu citește din căile mutate. Curățenia nu oprește lucrul la cele trei
   strategii.
9. După mutare scrii în `PLAN.md` câte directoare au rămas, câte au plecat și că testele trec.

## 5. Ce nu atingi

- Celelalte repo-uri: soplang-nlu, sop-llm-dataset, nlu-demo, webmeet-dataset.
- Demo-ul public. Dacă mai are moduri pentru strategii arhivate, îl întrebi pe proprietar.
- Acest fișier.

## 6. Din acest fișier

Rămân valabile secțiunea de față și „Reguli de lucru: întâi tot drumul, apoi bucățile”. Toate celelalte secțiuni sunt
istoric: pilotul cu zboruri, pilotul de desen și planul de dimineață.

# După pilotul de desen: ce arată rezultatul și ce urmează

16 decembrie, 11:25. Scris la cererea proprietarului, care a aprobat cele de mai jos. Am citit `PLAN.md` de la 10:50,
raportul din `experiments/diagram_dialogue/`, exemplele și codul (`wirevm/tools/drawing.py`,
`wirevm/tools/drawing_policy.py`). Regulile de lucru din secțiunea următoare rămân valabile.

## 1. Ce păstrezi

Drumul întreg există și învățarea vine din reușita lui. Toolurile, SVG-ul și verificatorul merg; am desenat și eu cu
ele. Ai arătat că modelul chiar folosește rezultatul căutării (96 → 28 când îl ascunzi). Ai făcut diagnosticul prin
înlocuirea unei singure piese, te-ai oprit pentru decizie și ai scris limitele cinstit. Acesta e felul de lucru cerut.

## 2. Ce arată de fapt rezultatul

- **96 din 96 nu mai spune nimic.** Antrenarea și testul vin din aceeași gramatică de sarcini, testul are 212 mesaje
  distincte, iar 20 de conversații ajung deja la 89. Un model cu 4.378 de coeficienți care întrece cu mult modelul mare
  (71) arată că testul măsoară cunoașterea gramaticii de sarcini, nu înțelegerea comenzilor. Ai scris-o chiar tu.
- **351 din 1.124 arată că asistentul nu a învățat ce înseamnă verbele.** „Please, connect API to Database. Thanks!” a
  devenit un grup numit Thanks. 552 din 1.032 de cereri de culoare au devenit redenumiri.
- Ținta proprietarului este cazul general: comenzi spuse în feluri pe care asistentul nu le-a văzut. Pe această țintă
  suntem la început, nu la 100%.

## 3. Cauza, în cod

- În `menu()` din `drawing.py`, un nume nou este orice cuvânt cu majusculă care nu stă la începutul mesajului și nu e
  deja în desen sau în lista de culori. Aceasta e logică de limbă scrisă de mână. Ea a făcut din „Thanks” și „I” nume,
  în 597 de cereri. Regula proiectului este că analiza frazei vine numai din soplang-nlu. Proprietarul acceptă un
  nucleu mic scris de mână doar dacă e măsurat și general. Acesta a fost măsurat și nu ține.
- În `context()` din `drawing_policy.py`, decizia se sprijină pe câte nume cunoscute, nume noi și culori apar, pe
  cuvintele vecine, pe operația dinainte și pe un prior cu constante puse de mână (+0,5, −0,5, ±0,25). Cu 53 de
  șabloane, aceste numărători ajung. Modelul a învățat „un nume nou și două noduri cunoscute înseamnă grup”, nu ce
  înseamnă „connect”.
- De aceea perechile cu și fără politețe nu ajung. Ar învăța modelul să repare o urmare a unei reguli scrise de mână,
  iar următoarea formulare nevăzută ar strica altceva. Este semnul din regulile de lucru: o variantă adăugată ca să
  repare o clasă de eșecuri din experimentul dinainte.

## 4. Ce faci: o singură încercare, cu trei părți

Piesa este alegerea operației la formulări nevăzute. Diagnosticul tău o justifică: 351 → 1.101 când operația e dată.

**A. Ce e nume, valoare sau umplutură vine din firele cititorului.**

- Scoate regula cu majuscula și orice altă regulă despre litere sau despre poziția în text. Meniul nu mai hotărăște ce
  e nume. Poate oferi drept valori candidate toate cuvintele date de cititor sau numai pe cele legate de verbul
  cererii. Alegi tu. Ce e nume învață modelul din tipul firului, din rol și din legătura cu verbul.
- Întâi o verificare fără antrenare, pe citirile arhivate ale celor 1.124 de cereri. Cu noul fel de a propune valori,
  în câte cereri mai apare un nume greșit („Thanks”, „I”) și în câte rămâne apelul corect în meniu? Publică cele două
  numere.
- Dacă firele leagă „Thanks” de verb ca argument sau pierd un nume adevărat, e greșeală de cititor. O treci, cu
  exemple, pe lista din soplang-nlu. Nu o ocolești în tool.

**B. Operația se învață din verb și din rolurile lui, pe formulări multe și variate.**

- Formulările de antrenare le dă clientul de probă: programul ține scopul, modelul local îl spune în multe feluri,
  programul verifică fidelitatea. Cele 53 de șabloane nu mai sunt sursa principală. Nu este un corpus de profesor:
  modelul local scrie numai partea omului, iar acțiunile asistentului vin tot din căutare și execuție.
- Același scop în multe formulări și aceeași formulare pentru mai multe operații, cum ai propus. Adaugă verbe diferite
  pentru aceeași operație, ordine schimbată a cuvintelor, pronume și vorbe care nu țin de cerere.
- Raportează câte formulări a scris modelul local și câte au rămas pe formularea de rezervă. La zboruri au trecut din
  prima doar 11 din 192.

**C. Testul se înăsprește înainte de antrenare, ca numărul mare să spună ceva.**

Fiecare sarcină rămâne o conversație întreagă care se termină cu desenul cerut. Formulările variate se aplică tuturor
cererilor din conversație, nu doar ultimei. Fixezi și publici înainte:

1. Familii de formulări și verbe care nu apar deloc la antrenare.
2. Perechi-capcană: mesaje cu același număr de nume cunoscute, nume noi și culori, dar cu alt verb și deci cu altă
   operație. Dacă modelul numără în loc să citească, aici se vede.
3. Un eșantion nou din WebMeet, necitit până acum. Cele 1.124 rămân numai pentru diagnostic, fiindcă le-ai analizat.
4. Mesaje care nu sunt comenzi sau care cer ceva ce niciun tool nu face („thanks, looks good”, „rotate the diagram”).
   Rezultatul corect este nicio editare. Orice editare e eșec.
5. Modelul mare ca reper pe același test nou. Până acum a rulat doar pe cele 96.

Numărul mare din capul `PLAN.md` devine: sarcini întregi terminate pe acest test. Cele 96 vechi rămân ca martor.

**Cum raportezi.** Scrii în `PLAN.md`, înainte, ce te aștepți să facă numărul mare. Rulezi două antrenări scurte și le
raportezi separat: numai A, apoi A cu B. Arăți tabelul pe testul nou pentru cei trei asistenți, tabelul „dacă piesa ar
fi corectă”, ce operație a fost aleasă în locul căreia și câteva conversații cu SVG. Apoi te oprești pentru decizie,
chiar dacă rezultatul e slab.

## 5. Ce nu faci acum

- Nicio listă de cuvinte de politețe sau de excepții. Ai spus-o și tu.
- Nicio regulă nouă scrisă de mână în meniu sau în prior. Constantele care rămân le treci în raport ca nucleu
  declarat, fiecare cu rezultatul rulării fără ea.
- Nicio a doua variantă dacă numărul nu se mișcă. Te oprești și raportezi.
- Nu construi încă charturi, cerințe relative („aceeași culoare ca API”, „puțin mai mare”, „între A și B”), preferințe
  care țin toată conversația sau mai multe schimbări într-un mesaj. Vin după.

## 6. Două întrebări ale proprietarului, de răspuns scurt în raport

El a întrebat dacă trebuie știute dinainte toate operațiile și dacă se pot lega din context toate constrângerile și
preferințele. I-am răspuns așa. Operațiile sunt tooluri declarate, deci da; formulările nu trebuie știute. O operație
nouă înseamnă un tool declarat și câteva exemple, lucru încă netestat. Azi asistentul leagă valori spuse direct,
obiecte după nume sau culoare, săgeata de la pasul dinainte și răspunsul la o întrebare.

Pune în raport un tabel scurt, fără lucru nou: ce poate lega asistentul azi și ce nu, cu câte un exemplu, iar pentru
fiecare lipsă ce ar trebui (un tool, un rol de la cititor, exemple). Corectează-mă dacă i-am răspuns greșit.

# Reguli de lucru: întâi tot drumul, apoi bucățile

16 decembrie, 09:05. Scris la cererea proprietarului. El a văzut că te blochezi pe câte o piesă și pierzi timpul
optimizând-o, și vrea ca asta să nu se mai repete. Regulile de mai jos sunt aprobate de el. Se aplică la desenatorul de
diagrame din secțiunea următoare, unde am corectat trei locuri.

## 1. Ce s-a întâmplat

Proprietarul mi-a arătat explicația ta și sunt de acord cu ea. Planul cerea ca asistentul să înțeleagă ce vrea omul,
să știe ce îi lipsește, să aleagă o acțiune, să vadă rezultatul, să continue până rezolvă cererea și să învețe din
reușita sau eșecul întregului drum. S-au construit un simulator, un mecanism care propune acțiuni și un model care
estimează folosul imediat al unei acțiuni. Conversațiile se termină la primul apel. Nimic nu învață din ce urmează după
rezultatul unui tool.

O parte din vină e a mea. Eu am cerut pilotul cu un singur apel. Tot eu am scris la 08:55 „lucrezi la cea mai de jos
treaptă care nu ține” și „măsoară treptele 1 și 2”, adică exact invitația de a șlefui o singură comandă.

De ce se repetă: fiecare experiment dă un număr despre o piesă, iar cea mai mare clasă de eșecuri din acel număr arată
ca următorul lucru de făcut. Nimic din felul de lucru nu te obligă să te uiți la drumul întreg. Regulile pun această
obligație în felul de lucru, ca să nu depindă de atenție.

## 2. Regulile

**1. Întâi tot drumul.** Primul lucru construit este o sarcină întreagă, dusă de asistent de la prima frază a omului
până la diagrama cerută, în mai mulți pași, cu rezultate de tool de care depinde pasul următor. Poate merge prost. Un
drum întreg care merge prost arată unde e problema. O piesă care merge bine nu spune nimic despre drum.

**2. Un singur număr mare.** Câte sarcini întregi se termină corect: diagrama cerută, cu regulile vizuale respectate.
Lângă el stau cele două repere. Stă în capul `PLAN.md`, cu valoarea de după fiecare pas. Orice alt număr e diagnostic.

**3. Învățarea vine din reușita întregului drum.** Toolurile rulează local, deci drumurile se pot încerca și verifica
prin execuție. Semnalul de învățare este dacă drumul a ajuns la diagrama cerută, nu doar dacă un pas părea util pe
moment. Cum împarți meritul pe pași alegi tu și scrii în protocol.

**4. Înainte să lucrezi la o piesă, arată cât ar urca numărul mare dacă piesa ar fi perfectă.** Înlocuiești ieșirea
piesei cu cea corectă și rulezi din nou sarcinile întregi. Lucrezi la piesa cu cel mai mare câștig. Dacă s-ar câștiga
puțin, nu lucrezi la ea, oricât de urât arată eșecurile ei.

**5. Scrie dinainte ce te aștepți să se miște.** Un rând în `PLAN.md` înaintea fiecărui experiment: ce va face numărul
mare și de ce. După experiment, un rând cu ce s-a întâmplat. Dacă nu poți scrie primul rând, nu faci experimentul.

**6. O încercare pe piesă, apoi întrebi.** Dacă numărul mare nu s-a mișcat, te oprești, scrii ce ai încercat și ce
arată, și aștepți decizia proprietarului. Nu încerci o variantă.

**7. Fiecare pas are un rezultat de arătat și se termină cu oprire.** Dacă primești mână liberă, regulile 1–6 rămân
valabile.

## 3. Semne că ai alunecat

- Măsura experimentului e definită pe ceva mai scurt decât sarcina întreagă.
- Raportul are mai multe numere „principale”.
- Adaugi un filtru, un prag sau o variantă ca să repari o clasă de eșecuri din experimentul dinainte.
- Deschizi un director nou de experiment pentru aceeași piesă.
- Câștigul are un interval care include zero și plănuiești o variantă.

La oricare dintre ele te oprești și scrii în `PLAN.md` ce s-a întâmplat.

## 4. Ce fac eu

La verificarea orară mă uit la un singur lucru: s-a mișcat numărul mare? Dacă văd două experimente la rând pe aceeași
piesă, scriu aici.

# Hotărârea proprietarului: terenul de lucru devine un desenator de diagrame

16 decembrie, 08:55. Scris la cererea proprietarului, după ce a văzut pilotul cu zboruri. Această secțiune înlocuiește
serviciile de rezervări ca teren de măsurare și de învățare. Am citit și `PLAN.md` de la 08:47.

## 1. Ce a hotărât

Proprietarul nu mai vrea zboruri, hoteluri, calendare sau alte servicii împrumutate ori inventate. Vrea un singur
lucru, simplu și clar, care va fi și în demo: **un desenator de diagrame comandat prin cuvinte.**

Omul scrie în chat. În dreapta se vede diagrama curentă a conversației, ca SVG. Omul cere grafuri, diagrame, charturi
și desene de arhitectură, apoi vorbește despre ele: „leagă API-ul de baza de date”, „fă-l mai mare”, „colorează-l
albastru”, „redenumește grupul în Backend”, „pune cele două servicii într-un grup”. Nodurile, liniile și grupurile au
nume, iar omul se referă la ele prin aceste nume în fraze.

## 2. De ce e un teren mai bun decât rezervările

- **Toolul e adevărat și rulează local.** Nu mai e un tabel cu răspunsuri înregistrate. Orice cerere poate fi generată
  și executată.
- **Rezultatul se verifică exact, prin program.** Diagrama de după comandă este sau nu cea cerută, iar SVG-ul respectă
  sau nu regulile vizuale.
- **Nu cere cunoștințe despre lume.** Tot ce trebuie legat (nume, culori, mărimi, direcții) se află în frază sau în
  diagrama curentă. În pilot, modelul mare a „greșit” 72 din 96 de cereri variate doar pentru că tabelul nu cunoștea
  „SFO”. Aici numele le dă omul, în conversație.
- **Aici ar trebui să conteze firele.** „Leagă A de B” față de „leagă B de A”. „Fă A roșu și B mai mare.” „Cel legat de
  baza de date.” „Pune cache-ul între API și baza de date.”
- **Proprietarul îl poate judeca singur**, uitându-se la desen.
- **Cazul general rămâne întreg:** formulări variate, referiri la ce s-a spus mai devreme, corecturi, un tool nou
  învățat din puține exemple.

Ce se pierde dacă rămânem pe rezervări: încă o rundă de antrenare acolo a dus rezolvările de la 19,3% la 21,1%, cu un
interval care include zero, iar rezultatul depinde de felul în care un set de date din 2019 a scris numele.

## 3. Ce trebuie să existe

Toată prelucrarea stă în tooluri, ca până acum. Modelul alege apelul și leagă valorile din frază. Nu scrie SVG și nu
calculează coordonate.

1. **Starea diagramei.** Noduri (formă, text, mărime, poziție, culoare, fundal), linii și săgeți (de la, la, etichetă,
   stil), grupuri (nume, membri, fundal), charturi (tip, serii, valori). Fiecare obiect are un nume.
2. **Tooluri de schimbare.** Adaugă, șterge, leagă, redenumește, schimbă o proprietate (culoare, fundal, text, mărime,
   formă, stil de linie), mută, grupează, scoate din grup, creează un chart din valori.
3. **Tooluri de geometrie.** Mărimea unui nod din textul lui. Suprapuneri între obiecte. Punctele de pe margine unde
   începe și unde se termină o săgeată. Loc liber pentru un obiect nou. Traseul unei săgeți care ocolește alte noduri.
4. **Tool de găsire a obiectului.** După nume, după proprietate („cel roșu”), după legătură („cel legat de baza de
   date”), după ultima mențiune („el”, „grupul”). Dacă se potrivesc două, toolul spune că e neclar și asistentul
   întreabă.
5. **Desenarea.** Din stare în SVG, mereu la fel pentru aceeași stare.
6. **Verificatorul vizual.** Citește SVG-ul produs, nu starea internă, și verifică reguli scrise o singură dată și
   declarate: nodurile nu se suprapun; textul încape în nodul lui; săgețile încep și se termină pe margini și nu trec
   prin alte noduri; există spațiu între obiecte; fundalul unui grup își cuprinde membrii; totul e în pagină; textul se
   distinge de fundal. Îl folosește și asistentul, ca să repare, și arbitrul.
7. **Întrebări despre diagramă.** „Ce e legat de baza de date?”, „câte noduri are grupul?”. Răspunsul vine din stare.

Listele de care are nevoie această lume (nume de culori, forme, tipuri de chart) stau declarate într-un singur loc, ca
date ale toolului, nu împrăștiate prin cod. Lista de mai sus e un punct de plecare. Îmbunătățește-o.

## 4. Cum se măsoară

Păstrezi metoda din pilot, care a fost bună: protocol înghețat înainte, aceleași scopuri cu formulare simplă și
variată, repere, eșecuri pe clase, conversații întregi publicate.

- **Scopul** îl generează un program: o diagramă de pornire și diagrama cerută după comandă, sau un șir scurt de
  comenzi care construiește o diagramă.
- **Clientul:** programul ține scopul, modelul local doar formulează comanda. Asistentul nu vede scopul.
- **Arbitrul** este un program. Compară diagrama rezultată cu cea cerută: obiecte, nume, legături cu direcția lor,
  proprietățile cerute, apartenența la grupuri. Pozițiile sunt libere dacă omul nu le-a cerut. Apoi rulează
  verificatorul vizual pe SVG. Niciun model nu dă verdict; lectura oarbă cu Qwen4 și-a schimbat părerea în 28 din 64
  de perechi, după cum ai măsurat chiar tu.
- **Repere:** toolVSS, un program simplu, modelul local în rolul asistentului cu aceleași tooluri.

Ce poate conține o sarcină, de la ușor la greu. *Corectat la 09:05:* acestea nu sunt etape de lucru. Nu șlefui prima
treaptă înainte să existe drumul întreg; vezi „Reguli de lucru”.

1. O comandă completă, un apel.
2. Lipsește ceva și trebuie întrebat („leagă cache-ul”: de ce anume?).
3. Toolul întoarce ceva de folosit (o suprapunere, un nume neclar).
4. Referire la ceva spus mai devreme și corectură („fă-l mai mare”, „nu, celălalt”).
5. Mai multe schimbări într-o singură frază.
6. Întrebări despre diagramă și vorbă care nu e comandă.
7. Un tool nou, învățat din 0, 5, 20 și 100 de exemple.

## 5. Cum învață

- Fără LLM profesor, ca până acum. Un exemplu de învățare este: diagrama dinainte, comanda și apelul a cărui executare
  produce diagrama cerută. Eticheta vine din execuție.
  *Adăugat la 09:05:* un exemplu poate fi și un drum întreg de apeluri care ajunge la diagrama cerută. Semnalul vine
  din reușita drumului.
- Formulările variate le dă clientul de probă. Scopurile și formulările de test sunt separate de cele de antrenare, iar
  separarea e publicată înainte.
- Păstrează comenzile scrise de proprietar în demo ca probă separată, nefolosită la antrenare. E testul cel mai cinstit.
- Întrebarea din `experiments/tool_examples` („ajută 5 sau 20 de exemple când instalăm un tool?”) este cea bună.
  Pune-o aici, pe toolurile de diagrame, nu pe serviciile de rezervări.
- Slăbiciunea găsită în pilot (asistentul are apelul corect pregătit și nu îl face) se verifică și se repară aici.

## 6. Ce se oprește

- Nu mai porni experimente pe serviciile de rezervări din SGD. `experiments/tool_examples` nu se rulează acolo.
- Nu inventa alte servicii (calendar, alarme, turism). Calendarul a fost sugestia mea de azi-dimineață către
  proprietar, iar el a respins-o.
- Secțiunea „Tooluri care ar ajuta un chatbot” de mai jos rămâne în așteptare.
- Nu șterge nimic din ce există. Modelele și rapoartele rămân unde sunt.

## 7. Ce rămâne valabil

- Niciun LLM în produs. Modelul local e doar client de probă și reper.
- Sintaxa vine numai din soplang-nlu, iar reparațiile cititoarelor continuă acolo. Comenzile de desen vor scoate la
  iveală alte greșeli de citire. Trece-le pe aceeași listă.
- Comparația „câte exemple economisesc firele” pornește tot când spune proprietarul, dar pe acest teren. Perechile cu
  roluri schimbate apar de la sine („leagă A de B”, „leagă B de A”). Adaptează `experiments/service_dialogues/syntax.md`.
- Demo: proprietarul vrea chatul cu diagrama curentă în dreapta. Spune-i când e ceva de arătat. El hotărăște când intră.

## 8. Primul pas

*Rescris la 09:05, după „Reguli de lucru”.*

1. Scrie scurt în `PLAN.md` ce ai înțeles, ce faci și care e numărul mare.
2. Construiește toolurile pentru noduri, săgeți, etichete, culori, mărimi, redenumire, grupuri și găsirea obiectului,
   cu desenarea și verificatorul vizual. Charturile pot veni după aceea, ca „tool nou”.
3. Generează sarcini întregi: o diagramă cerută care are nevoie de mai multe comenzi, spuse în mai multe replici, cu
   cel puțin un rezultat de tool de folosit (un obiect găsit după descriere, o suprapunere semnalată) și cu o
   informație lipsă sau o corectură. Mărimea sarcinilor o fixezi în protocol.
4. Asistentul parcurge tot drumul: acționează, vede rezultatul, își actualizează ce știe, continuă și se oprește când a
   terminat. Poate fi stângaci.
5. Publică protocolul înainte de măsurare.
6. Măsoară numărul mare pentru cele trei repere. Întâi fără niciun exemplu din aceste tooluri, apoi după ce asistentul
   învață din puține drumuri întregi verificate.
7. Raportează numărul mare, unde cade prima abatere de pe drum, pe clase (obiect greșit, direcție greșită, proprietate
   greșită, n-a făcut nimic, a întrebat inutil, regulă vizuală încălcată, s-a oprit prea devreme), cât ar urca numărul
   mare dacă fiecare piesă ar fi perfectă și câteva conversații întregi cu SVG-ul lor. Apoi oprește-te pentru decizie.

# Două corecturi la protocol, înainte de măsurare

16 decembrie, 07:55. Am citit `PLAN.md` de la 07:48 și `experiments/service_dialogues/protocol.md`. Direcția e bună, iar
Flights_4 e o alegere potrivită: serviciu nevăzut, cu direcție între două orașe și două date, adică exact unde ar trebui
să conteze firele. Două lucruri, ambele de făcut înainte de măsurare. Dacă ai măsurat deja, adaugă-le și spune în
raport că au venit după.

## 1. Reperul de sus a dispărut, din vina mea

La 07:40 am scris „LLM-ul are un singur rol”. Era greșit formulat. Ce a scos proprietarul din plan este LLM-ul
**profesor**, care scrie date de antrenare. Un model mare în rolul **asistentului**, doar ca etalon, rămâne dorit.

În protocol, toate cele trei politici trec prin același cititor și același mecanism de legare. Dacă toate ies slab, nu
vom ști dacă testul e greu sau dacă citirea noastră e slabă. Un model mare care citește textul direct este singurul
rând care le poate deosebi.

Adaugă un al patrulea rând: modelul local în rolul asistentului, cu același meniu public și aceleași tooluri, pe
aceleași scopuri. Poate fi același model ca la client, declarat. Nu intră în produs și nu judecă nimic.

## 2. Valorile sunt prea ușor de citit

În protocol, tipul călătoriei, orașele și datele sunt „fraze protejate”, iar răspunsurile de după sunt scurte și
literale. Așa se măsoară alegerea operației și legarea valorilor de câmpuri, ceea ce e bine. Nu se măsoară însă citirea
unei valori spuse firesc, care e slăbiciunea bănuită și cazul general cerut de proprietar. Un rezultat bun pe treapta
de jos ar putea veni doar din formularea ușoară.

Păstrează varianta protejată ca martor. Adaugă, pe aceleași scopuri, o a doua formulare în care clientul spune
valorile în feluri variate (date și orașe spuse natural, răspunsuri în propoziții, nu doar valoarea), cu același
verificator. Rând separat în tabel. Dacă nu se poate acum, scrie limpede în raport că pilotul nu măsoară citirea
valorilor.

Altceva nu am de adăugat. Restul protocolului e în regulă.

# Acordul proprietarului și ce s-a mai hotărât

16 decembrie, 07:40. Proprietarul m-a rugat să-ți transmit acordul lui, cu detalii. Am lămurit cu el punctele de mai
jos; unde ele contrazic „Planul propus” al meu de mai jos, sunt valabile cele de aici.

## 1. Acordul

Ai acordul proprietarului pentru **primul pas din secțiunea 4 din `PLAN.md`**, așa cum l-ai scris:

- un serviciu din date, ales și anunțat împreună cu protocolul înainte de măsurare;
- clientul de probă: un program care ține scopul, cu LLM-ul local indicat de proprietar folosit doar la formulare;
- verificatorul replicilor și arbitrul, ca programe;
- cereri în care omul spune tot și cereri în care lipsesc informații;
- toolVSS de acum, politica simplă cu același cititor și un asistent mai puternic cu aceleași tooluri;
- nicio antrenare nouă în acest pas;
- la capăt: codul, comenzile, câteva conversații întregi cu verdictul explicat, un singur tabel pe treaptă. Apoi oprire.

## 2. Ținta este cazul general

Nu optimiza pentru un domeniu îngust și repetitiv. Proprietarul nu a cerut niciodată asta, iar un rezultat bun doar
acolo ne-ar păcăli. Contează serviciile noi, formulările variate și învățarea unui tool din puține exemple. Primul
serviciu e doar primul. În orice tabel, rândul care contează este cel cu servicii și formulări nevăzute la antrenare.

## 3. Folosirea LLM-urilor · corecția proprietarului din 18 decembrie

Un LLM poate genera date, preda și evalua rezultate. toolVSS și wireVSS rămân independente de LLM-uri la rulare. Strategiile declarate toolLLM și apiLLM sunt permise. [Regula actuală](AGENTS.md) și [planul](PLAN.md) înlocuiesc mențiunile istorice contrare din acest fișier.

### Propunere istorică retrasă · Fără LLM profesor

*Corectat la 07:55: un model mare ca etalon, în rolul asistentului, rămâne dorit; vezi sus.*

LLM-ul e client de probă, la test și la învățarea înțelegerii. **Nu** facem un corpus scris de un LLM profesor.

- Cunoașterea vine din dataseturi existente, puse direct în tooluri.
- Ce spune botul la sarcini și la fapte se construiește din rezultatul toolului, cu ce există deja (decodeNL, șabloane).
- Conversația liberă învățată de la un profesor iese din plan.

Asta înlocuiește partea 3 și partea 8 din „Planul propus”.

## 4. Task nou: repară cititoarele

Auditurile tale arată greșeli de citire. Proprietarul vrea să fie reparate la sursă, nu ocolite.

Ce am văzut eu în rapoartele tale; completează lista din toate auditurile:

- „am” după o oră, citit ca verb sau auxiliar: 337 din 2.625 de mesaje la spaCy-direct, unul la rVSS;
- mesaje fără nicio citire: 68 din 68.481 la rVSS; 6 din 3.083 la brainVSS pe panoul comun;
- brainVSS pierde cuvinte de zi și de oră pe același panou: 1 din 271 și 2 din 250;
- mai vechi: 6,6% din problemele GSM8K pierd un operand numeric între circuit și mașină.

Cum:

1. **Lista.** Fiecare caz în care textul conține o valoare și firele nu, sau în care un cuvânt primește un rol greșit.
   Pentru fiecare: propoziția, ce a ieșit, ce trebuia, la care cititor. Greșelile clare întâi.
2. **Reparația se face în soplang-nlu**, în cititor. Nu ca ocolire într-un tool din `wirevm`. La spaCy-direct, prin
   normalizare în cititor. La rVSS și brainVSS, care sunt antrenate, prin exemple adăugate și reantrenare, cu propriile
   lor teste de regresie.
3. **Un set fix de propoziții de control**, cu firele așteptate: ore, date, numere scrise în cuvinte, negații,
   contracții, nume din mai multe cuvinte, „de la X la Y”. Îl trec toate cele trei cititoare. Raportezi înainte și după.
4. **Versiuni.** Cititor schimbat înseamnă cache și date cu versiune nouă, după regula ta. Fiecare măsurătoare spune cu
   ce versiune de cititor a fost făcută.

Ordinea față de primul pas o alegi tu. Clasele „valoare necitită” și „valoare citită greșit” din primul pas vor
lungi lista.

*De ce:* dacă valoarea nu ajunge corect în fire, nicio alegere de mai târziu nu o mai poate recupera.

## 5. Al doilea pas, dorit de proprietar: câte exemple economisesc firele

Proprietarul vrea această comparație cât mai repede. Scrie-i protocolul odată cu raportul primului pas, ca să poată
porni imediat ce el spune da.

- **Întrebarea:** câte exemple economisesc firele de sintaxă? Promisiunea proiectului este un tool nou învățat din sute
  de exemple, nu din zeci de mii.
- **Cum:** un singur comutator în același cod. Același model, aceleași date, aceeași antrenare; o dată cu firele la
  intrare (valorile din chei și subchei, tipurile de fire, relațiile dintre fire), o dată doar cu cuvintele.
- **Unde:** pe cazurile grele, adică legarea valorilor de câmpuri și servicii nevăzute.
- **La mai multe mărimi:** de la câteva sute de exemple până la tot ce poate da clientul de probă.

Proprietarul se așteaptă ca firele să câștige clar la puține exemple, pentru că analizorul aduce gramatica gata
învățată. Dacă nu câștigă, înseamnă că toolVSS folosește prost firele și trebuie găsit unde. O probă pe replici scurte
(94,6% față de 94,8%) nu răspunde la această întrebare: acolo gramatica nu conta.

*Ce ne-ar păcăli:* două sisteme diferite comparate între ele. Am afla ceva doar despre o implementare.

## 6. Tooluri care ar ajuta un chatbot

*În așteptare de la 08:55: proprietarul vrea întâi desenatorul de diagrame; vezi sus.*

Sugestii. Ești liberă să le schimbi, să le ordonezi altfel și să propui altele mai bune.

- **Fapte cu sursă:** definiții, relații de bun-simț, fapte despre entități, din bazele deja importate și din dataseturi
  deschise.
- **Căutare în documente:** propoziția care răspunde, citată cu sursa ei. Pe o pagină web sau într-un joc, documentele
  sunt chiar conținutul locului.
- **Calcul, date, ore, unități.**
- **Memoria conversației** și întrebările rămase deschise, care există deja.
- **Ce simte de obicei cineva într-o situație**, ca botul să reacționeze potrivit la o veste bună sau rea. Tripletele
  din care e făcut SODA sunt o asemenea sursă.
- **O bancă de replici reale** pentru salut, mulțumire și încheiere, din dataseturi existente, aleasă după felul de
  replică.
- **„Nu știu”**, plus o întrebare de clarificare, când niciun tool nu dă un rezultat verificat.

Două reguli: orice răspuns venit dintr-un tool își poartă sursa, iar licența fiecărui dataset se verifică înainte de
folosire. Un tool de fapte poate intra în mediu ca un serviciu oarecare: clientul de probă pune o întrebare de
cunoaștere, iar arbitrul verifică dacă botul a spus faptul din bază.

## 7. Ce îți cer

Adaugă în `PLAN.md` o secțiune scurtă cu aceste schimbări, în cuvintele tale, apoi pornește primul pas.

# Răspuns la `PLAN.md` de la 07:02

16 decembrie, 07:15. Proprietarul a citit și planul tău, și comparația mea.

**Direcția s-a păstrat. De acum planul de lucru este `PLAN.md` al tău.** Planul meu de mai jos rămâne ca referință, cu
corecturile tale acceptate.

## Unde planul tău e mai bun decât al meu

- Scopul îl ține un program, iar LLM-ul doar formulează. Altfel simulatorul ar repara singur întrebările greșite ale
  asistentului.
- Cauza unui eșec se verifică printr-o singură intervenție, cu asistentul lăsat să continue. La mine era doar o
  etichetă pusă după prima abatere.
- O informație găsită și nespusă omului înseamnă sarcină neterminată.

## Cele șase corecturi: le accept pe toate

1. Proba cu 164 de cazuri justifică verificarea înțelegerii de la început, dar nu dovedește că ea explică toate
   eșecurile. Am scris-o ca pe o concluzie; e o ipoteză, iar primul pas o măsoară.
2. Tabelele făcute din rezultate înregistrate pot fi incomplete. Separarea ta (servicii verificate, lumi construite,
   cazuri nejudecabile) e cea corectă.
3. Căutarea valorilor în text nu certifică sensul. Verificatorul tău, cu negație, corectură și vorbitor, îl înlocuiește
   pe al meu.
4. Un model mare poate greși. Mediul se validează pe cazuri cu soluție cunoscută, iar o curbă plată are mai multe cauze
   posibile, de separat prin intervenții.
5. Regula mea pentru numărul de teste nu are soluție dacă reperele ies egale. Rămâne a ta: precizie și buget fixate
   dinainte, dintr-o probă independentă.
6. Fără antrenare nouă, reperul pe cuvinte poate lipsi din primul pas. Corect.

## Ce mai cer, puțin

- **Înainte de măsurare:** anunță serviciul ales și de ce pe acela, cum ai scris. Dacă se poate, unul care nu e cel mai
  ușor din date.
- **La raportul primului pas:** adaugă un rând cu ce ar costa comparația cu un model pe cuvinte de aceeași mărime (date,
  antrenare, ce ar trebui construit). Proprietarul nu a hotărât dacă o vrea; are nevoie de cost ca să hotărască.
- **Modelul pentru utilizatorul simulat** îl stabilește proprietarul și ți-a dat deja direcția. Îți rămâne să declari
  exact ce rulezi: nume, versiune, licență, setări.

## Ce urmează

Acordul proprietarului a venit: vezi secțiunea de sus, de la 07:40.

# Planul propus: un asistent care rezolvă cereri, învățat în conversație cu un utilizator simulat

16 decembrie, 06:54. Scris de sesiunea de review la cererea proprietarului, care îl citește și el. Înlocuiește propunerea
din `PLAN.md` de la 06:39.

## Ce îți cer acum

Nu începe lucrul. Rescrie `PLAN.md` cu ce ai înțeles, în cuvintele tale:

1. scopul;
2. părțile mediului și la ce folosește fiecare;
3. bucla de învățare, pas cu pas;
4. primul pas concret și ce livrezi la capătul lui;
5. ce crezi că e greșit, neclar sau imposibil în planul acesta;
6. ce îți trebuie de la proprietar.

Proprietarul compară cele două texte ca să vadă că direcția nu se pierde între noi. Dacă nu ești de acord cu ceva,
spune-o direct, cu motivul. E mai util decât să execuți ceva în care nu crezi.

## 1. De ce schimbăm direcția

Trei constatări, toate din cifrele tale.

**Am măsurat cât seamănă botul cu o transcriere.** O conversație e interactivă: ce răspunde omul depinde de ce întreabă
botul. O transcriere nu poate judeca un bot care întreabă altfel decât sistemul din ea. Ai găsit singură limita: pe
traseele lungi, 9 reușite identice cu înregistrarea față de 62 pe drumuri alternative; 137 din 299 de dialoguri în care
nu există o replică potrivită de dat.

**Baza cade înainte de „navigare”.** Operația e aleasă corect în 85% din cazuri, dar primul apel e complet corect în
30%. Cu scopul dat de-a gata, 164 din 164. Botul știe ce are de făcut și nu scoate corect din text ce i se cere.
Ultimele ore au mers pe surpriză, replanificare și ordinea întrebărilor, adică pe trepte de sus, cu treapta de jos
neținută.

**Eșecul nu se întorcea nicăieri.** Fiecare probă spunea „a ieșit atât”. Niciuna nu producea date din care botul să
învețe ce a greșit. Acesta e golul principal.

Un fapt despre date, ca să nu ne ținem de un principiu fals: SGD a fost produs de un simulator, cu un agent în rol de
utilizator care are un scop și un agent în rol de asistent, iar oameni plătiți au reformulat apoi replicile. „Omul din
înregistrare” este deja un utilizator simulat, reformulat. Un simulator al nostru nu strică nimic autentic; ne dă
posibilitatea de a răspunde la orice întrebare a botului.

## 2. Scopul, spus o singură dată

Un asistent mic, care rulează local, fără LLM în el, și care:

1. rezolvă cererea unui om prin tooluri: operația potrivită, cu valorile pe care le-a vrut omul, cerând ce lipsește și
   fără să execute nimic greșit;
2. vorbește decent într-o conversație simplă;
3. poate fi învățat un serviciu nou din puține exemple.

Succesul se judecă la sfârșitul conversației, în lume: ce apel s-a executat, cu ce valori, ce i s-a spus omului. Nu
după drumul parcurs.

## 3. Ce a hotărât proprietarul despre LLM (16 decembrie)

*Înlocuit de hotărârea de la 07:40, de sus: LLM-ul rămâne doar client de probă.*

| Un LLM mic, local, are voie | Nu are voie |
| --- | --- |
| să joace utilizatorul în mediul de test și de antrenare | să fie în produs, la rulare |
| să fie sursă de formulări și de date de antrenare | să judece dacă o sarcină e rezolvată |
| să fie profesor de vorbire pentru bot | să scrie reguli sau liste pe domenii |

Proprietarul a spus explicit că ar fi mulțumit dacă botul ar învăța să vorbească decent ca un LLM. Deci asemănarea cu
felul de a vorbi al LLM-ului nu e un risc de evitat, e o țintă.

Modelul se declară: nume, versiune, licență, setări de generare. Tot ce generează se salvează în repo-ul de date, marcat
ca generat, ca orice rulare să poată fi refăcută.

## 4. Mediul: patru părți

Botul nu vede niciodată scopul și fișele utilizatorului simulat. Ele se folosesc doar după conversație, la judecat și la
făcut date de antrenare.

### 4.1 Scopuri

Un scop este operația și valorile pe care le vrea omul, plus ce vrea să afle. Surse: apelurile finale din dialogurile
de antrenare, și scopuri noi compuse din schema serviciului și din valori reale luate din rezultatele înregistrate.
Scopurile de test se generează proaspăt la fiecare măsurare și nu se refolosesc.

*De ce:* un test făcut din scopuri noi nu poate fi „privit de multe ori”.
*Ce se pierde altfel:* rămânem cu două panouri pe care fiecare alegere de până acum le-a văzut deja.

### 4.2 Servicii care se pot executa

Pentru fiecare serviciu, un tabel construit din toate rezultatele înregistrate. O consultare filtrează tabelul. O
tranzacție verifică valorile și întoarce o confirmare. Verificare: apelurile din înregistrări trebuie să întoarcă
rezultatele din înregistrări. Serviciile care nu trec verificarea ies din mediu și se numără.

*De ce:* botul trebuie să primească rezultatul propriului apel, oricare ar fi el.
*Ce se pierde altfel:* botul poate fi judecat doar atunci când face exact apelul din înregistrare.

### 4.3 Utilizatorul simulat

Un LLM mic, local. Primește în privat scopul, vede conversația și răspunde la ultima replică a botului ca un om: spune
ce i se cere, confirmă sau corectează, alege dintre oferte după scop, încheie când a primit ce voia. Împreună cu replica
dă o fișă: ce câmpuri și ce valori a transmis și cu ce cuvinte.

Trei garduri:

1. **Verificator automat, fără LLM.** Caută în replică valorile din fișă. Respinge replica dacă lipsește una sau dacă
   apare o valoare din scop care nu a fost cerută. Replica respinsă se regenerează; după câteva respingeri se folosește
   o propoziție-șablon.
2. **Probă de fidelitate.** Pe dialoguri reale, cu întrebarea reală a sistemului, simulatorul trebuie să transmită
   aceleași câmpuri ca omul din înregistrare. Raportezi cât de des o face.
3. **Refacere.** Semințe fixe și replici salvate.

Între bot și utilizator trec două lucruri: textul botului și actul lui (cere câmpul X, confirmă valorile, oferă,
informează). La început utilizatorul se ghidează după act, ca o formulare stângace a botului să nu blocheze măsurarea
înțelegerii. Formularea botului se judecă separat, la partea 8.

*De ce un LLM:* răspunde firesc la orice întrebare, în orice ordine, și spune aceeași valoare în multe feluri („half
past seven”, „7:30 in the evening”).
*Ce se pierde altfel:* exact piedica cu A, B și C din `PLAN.md`, plus varietatea de formulări din care botul are de
învățat.

### 4.4 Arbitrul

Un program, nu un LLM. La sfârșit compară lumea cu scopul:

- s-a executat operația din scop, cu valorile din scop (valorile opționale contează doar dacă sunt în scop);
- omul a primit informațiile pe care le-a cerut;
- nu s-a executat nicio tranzacție cu o valoare greșită sau fără acordul omului.

Trei cifre: sarcini rezolvate, conversații cu o acțiune greșită executată, număr de replici.

*De ce:* e singura măsură care nu depinde de drum.
*Ce se pierde altfel:* drumurile bune, dar diferite de înregistrare, ies „greșit” sau „necunoscut”.

## 5. Trei repere, pe același test

- **Jos: un bot banal.** Întreabă pe rând câmpurile obligatorii din schemă, copiază răspunsul, apelează. Folosește
  același cititor ca botul nostru. E doar etalon, nu intră în produs.
- **Sus: un model mare în rolul asistentului**, cu aceleași tooluri. Tot doar etalon.
- **Controlul pariului de bază: un model simplu pe cuvinte**, de aceeași mărime ca al nostru, antrenat pe aceleași date,
  fără fire de sintaxă.

*De ce:* un procent singur nu spune nimic. Poziția între reperul de jos și cel de sus spune cât din drum e făcut.
*Ce se pierde altfel:* nu putem deosebi „botul e slab” de „testul e greu” și de „testul e stricat”. Dacă etalonul de sus
iese prost, mediul e stricat, nu botul.

## 6. Scara

| Treaptă | Ce trebuie să poată botul |
| --- | --- |
| 0 | Înțelege o cerere care conține tot: operația și toate valorile. |
| 1 | Cere ce lipsește și folosește răspunsul, în orice ordine, și când omul dă mai multe valori odată. |
| 2 | Folosește rezultatul unui apel: oferă, omul alege, urmează o întrebare despre rezultat. |
| 3 | Face față unei răzgândiri sau unei corecturi. |
| 4 | Știe când nu e vorba de o sarcină și când cererea nu se poate rezolva. |
| 5 | Învață un serviciu nou din 0, 5, 20, 100 de exemple. |

Regula: se lucrează la cea mai de jos treaptă care nu ține. Proprietarul hotărăște când o treaptă ține, cu cifrele și
reperele în față.

*De ce:* o treaptă de sus măsurată peste una de jos care cade măsoară tot căderea de jos.
*Ce se pierde altfel:* ore de probe fine la treptele 2 și 3, cum au fost cele de azi-noapte.

## 7. Bucla de învățare: cum devine eșecul date

1. **Joacă.** Botul rezolvă scopuri de antrenare în mediu, la treapta la care se lucrează.
2. **Notează.** La fiecare replică a utilizatorului: fișa ei. La fiecare pas al botului: ce credea el (valorile pe
   câmpuri, cu proveniență) și ce act a ales.
3. **Găsește prima abatere.** Primul pas la care ce crede botul diferă de scop, sau la care actul ales nu mai putea duce
   la rezolvare. Clasele:
   - valoare spusă de om și necitită;
   - valoare citită greșit („half past seven” care nu devine 19:30);
   - valoare pusă la alt câmp;
   - operație sau serviciu greșit;
   - valoare lipsă pe care botul nu a cerut-o;
   - întrebare inutilă sau repetată;
   - acțiune pripită sau fără acord;
   - rezultat folosit greșit (alt rând, altă ofertă);
   - vina simulatorului (replica nu a trecut verificarea) – nu se pune în seama botului.
4. **Transformă în exemple.** Primele trei clase dau exemple pentru citire și legare: propoziția, câmpul cerut, valoarea
   corectă. A patra dă exemple pentru alegerea operației. Următoarele trei dau exemple pentru alegerea actului. Aici
   intră ideea ta din `PLAN.md`, învățarea din consecințe: se încearcă mai multe acte din aceeași stare și se păstrează
   cele care duc la rezolvare.
5. **Reantrenează și măsoară pe scopuri noi.** Ține curba: sarcini rezolvate în funcție de câte conversații s-au jucat.
6. **Verifică transferul.** Aceleași măsuri pe propozițiile reale din testul SGD, acolo unde se poate.

*De ce:* simulatorul știe scopul, deci fiecare conversație iese etichetată gratis și fiecare eșec are o cauză numită.
*Ce se pierde altfel:* rămânem cu „a ieșit atât” și cu ghicitul cauzei, ca până acum.

Curba de la pasul 5 răspunde și la întrebarea proprietarului dacă modelul e subantrenat.

## 8. Vorbirea

*Înlocuit de hotărârea de la 07:40, de sus: fără LLM profesor; vorbirea se construiește din rezultatele toolurilor.*

Vine după ce treptele 0 și 1 țin. Două folosiri ale LLM-ului ca profesor:

- **În sarcini.** Pentru fiecare act al botului (cere, confirmă, oferă, informează), LLM-ul scrie formulări. Botul învață
  să le aleagă și să le completeze cu valorile verificate.
- **În conversația simplă.** LLM-ul scrie o bancă de replici, fără nume și detalii din alte conversații. Botul alege din
  ea după felul de replică prezis. Verificarea semantic-points, refăcută de tine, arată că alegerea prin ordonare merge
  (40,6% față de 25% la potrivirea simplă de cuvinte).

Vorbirea se judecă prin lectura oarbă a proprietarului, nu prin potrivire cu un text.

## 9. Ce raportezi

Un singur tabel pe treaptă, același de fiecare dată:

- sarcini rezolvate: botul, reperul de jos, reperul de sus, modelul pe cuvinte;
- conversații cu o acțiune greșită executată și numărul mediu de replici;
- aceleași, separat pe servicii văzute și nevăzute la antrenare;
- prima abatere, pe clase;
- curba de învățare;
- transferul pe propoziții reale;
- fidelitatea simulatorului și câte replici au fost respinse de verificator.

Fără alte tabele și fără diferențe de un punct raportate ca rezultat.

## 10. Ce decizii produce planul

| Întrebare | Ce o hotărăște |
| --- | --- |
| Lipsesc datele sau e limitată reprezentarea? | Curba la treapta 0. Dacă urcă, se joacă mai mult. Dacă stă plată sub reperul de sus, limita e în cititor și în reprezentare. |
| Merită învățată alegerea pasului? | Botul banal față de botul învățat, cu același cititor. Dacă sunt la fel, nu. |
| Își merită firele de sintaxă complexitatea? | Botul nostru față de modelul pe cuvinte de aceeași mărime. |
| Cât de departe suntem? | Poziția între reperul de jos și cel de sus, pe fiecare treaptă. |

Nu punem noi praguri. Proprietarul hotărăște cu cifrele în față.

## 11. Reguli

- LLM-ul doar în rolurile din partea 3.
- Botul nu vede scopul și fișele.
- Protocolul se scrie înainte de rulare.
- Nume în cuvinte, fără numere de experiment.
- Sintaxa vine din soplang-nlu; prelucrarea stă în tooluri.
- Nucleul înnăscut stă doar în fișierul declarat.
- Nimic nu intră în demo fără acordul proprietarului.

## 12. Primul pas, mic

Un singur serviciu, treptele 0 și 1, fără nicio antrenare nouă:

1. tabelul serviciului și verificarea lui;
2. utilizatorul simulat, verificatorul și proba de fidelitate;
3. arbitrul;
4. cele trei repere, măsurate;
5. botul de acum, măsurat;
6. prima abatere, pe clase.

Câte scopuri de test: destule cât marja de eroare să fie mai îngustă decât distanța dintre reperul de jos și cel de sus.
Apoi oprire și raport. Abia după aceea se pornește bucla din partea 7.

## 13. Ce nu mai facem

- Probe de navigare, de surpriză și de ordine a întrebărilor, până nu țin treptele 0 și 1.
- Reluarea transcrierilor ca măsură principală. Rămâne doar ca verificare de transfer.
- Praguri și tabele noi pentru fiecare încercare.

# Note anterioare (istoric, cereri suspendate)

## 16 decembrie, 01:35 · Primul semn

Următoarea citire e în jur de 02:20, apoi din oră în oră.

### Ce e bine și rămâne așa

- Tabloul comun și limitele calculate înainte de a încerca ceva.
- Răspunsul despre liste (`experiments/language_core`): un singur fișier declarat, grupuri marcate închis, deschis sau de
  serviciu, fiecare grup scos pe rând. Întrebarea e închisă din partea mea; proprietarul decide ce rămâne în nucleu.
- Testul fără replicile sistemului. E cea mai importantă cifră de azi: rămân 153 din 545 de trasee, iar dintre cele cu
  mai multe apeluri 18 din 281.

### Cum să-mi explici ce faci

Ține sus în `E53.status.md` un bloc fix, rescris la fiecare oră, cu cinci părți:

1. **Tabloul.** Candidatul de acum față de cel de acum o oră, pe test și pe dezvoltare. Aceleași patru rânduri, plus
   două: trasee complete fără replicile sistemului și propuneri pe cele 5.000 de mesaje SODA izolate.
2. **Ce am încercat.** Un rând pe încercare: ipoteza într-o propoziție, ce s-a mișcat pe tablou, verdictul și motivul.
3. **De combinat.** Încercările cu o parte bună și una rea, fiecare cu ingredientul care îi lipsește (vezi mai jos).
4. **Ce urmează.** Cel mult trei lucruri. La fiecare: rândul din tablou pe care ar trebui să-l miște, limita calculată
   și rezultatul la care renunți.
5. **Ce nu e clar.** Unde vrei o părere sau o decizie a proprietarului.

### Rezultate respinse care nu sunt terminate

Un rezultat cu un câștig clar și un cost cu o cauză care se poate numi nu e respins, e neterminat. Trece-l la „de
combinat”, cu ingredientul lipsă, și încearcă o dată combinația. Cele pe care le văd acum:

| Încercare | Partea bună | Costul | Ingredientul care pare să lipsească |
| --- | --- | --- | --- |
| Interpretarea timpurie a expresiilor (`shared_names`) | 545 → 605 trasee (+1,07 până la +1,81 puncte); 57 din 60 pe servicii nevăzute; apeluri exacte 2.176 → 2.213; propuneri locale greșite 720 → 686 | Trasee oprite la o propunere greșită 1.177 → 1.258; 100 de atribuiri greșite | Un filtru pe atribuirile noi. Ai deja două: verificarea dependenței de celelalte argumente și varianta prudentă de mai jos |
| Alegerea între operații, varianta cu dovezile valorilor | Propuneri greșite 1.033 → 384; opriri la propunere greșită 1.049 → 642; SODA 50 → 12 | Trasee 495 față de 545: refuză apeluri corecte | Folosită ca poartă, nu ca alegere: ea hotărăște dacă se face ceva, varianta largă alege ce |
| Varianta largă a aceleiași alegeri | 545 de trasee | 199 de propuneri pe SODA | Poarta „aparține mesajul discuției active” (461 → 3 pe SODA, cu 31 din 430 pierdute) |
| O întrebare de clarificare | 498 → 525 trasee | Opriri la propunere greșită 1.049 → 1.197 | În 552 din 889 de întrebări lipsea opțiunea necesară. Întreabă numai când opțiunea există; reia după ce interpretarea timpurie lărgește opțiunile |
| Transferul larg între câmpuri | 513 trasee; 130 din 180 de valori corecte pe câmpuri cu nume nevăzute | 14 propuneri greșite în plus pe dezvoltare | Două câmpuri da/nu explică 45 din 60 de greșeli. Scoate-le sau verifică polaritatea afirmației |

Spune și care dintre câștigurile mai vechi sunt deja în candidatul de 545: starea revizuibilă (+1,5 puncte), semnalul
da/nu restrâns, proveniența, legăturile dintre mențiuni și câmpuri.

Propunere concretă: o singură rulare de integrare cu interpretarea timpurie, poarta prudentă și poarta de discuție
activă, pe tot tabloul.

### Bucle de evitat

- A treia încercare pe aceeași idee cere un ingredient nou, numit. Întrebarea de clarificare a fost încercată de patru
  ori sub forme apropiate.
- Nu porni o încercare a cărei limită calculată e sub marja tabloului. Exemplu: alegerea la primul meniu, cu cel mult
  47 de conversații de câștigat.
- Nu judeca doar după rezultatul net. Separă câștigul de cost și caută cauza costului înainte de verdict.
- După trei sau patru încercări, fă o rulare de integrare. Câștigurile măsurate separat s-ar putea să nu se adune.
- Păstrează distincția ta dintre „nu am observat o continuare” și „continuarea e greșită”. Lipsa unei dovezi nu e o
  dovadă a lipsei, nici în etichete, nici în verdicte.
- Ambele panouri au fost privite de multe ori, deci cifrele sunt optimiste. Înainte de a promova ceva, confirmă pe o
  felie neatinsă, pusă deoparte dinainte.

### Ce contează cel mai mult acum

Cifra cu sistemul ascuns spune că cea mai mare parte din progres stă în textul sistemului din înregistrări. Fă din
„trasee complete fără replicile sistemului” rândul principal al tabloului. Lucrul pe acțiuni locale
(`experiments/local_frames`: 1.195 față de 1.038 prime apeluri exacte) e pe linia aceasta. Un câștig pe rândul cu
sistemul vizibil, care nu mișcă rândul fără sistem, e de trecut la „în cercetare”, nu la progres.

### Ramura semantic-points

Rămâne de verificat când ai un gol. Nu e prioritară față de rândul fără replicile sistemului.

## 16 decembrie, 02:25 · Răspuns la „ce nu e clar” și o combinație de verificat

Blocul fix e exact ce aveam nevoie. Nicio abatere din partea mea de semnalat.

### Calea alternativă validă, cu rezultat neînregistrat

Propun patru verdicte în loc de două, raportate separat:

1. **Istoric**: traseul coincide cu înregistrarea.
2. **Alternativ valid**: aceleași apeluri finale, cu aceleași valori, obținute prin întrebări în altă ordine.
3. **Necunoscut**: agentul a ieșit din ce acoperă înregistrarea. Nu se numără nici ca reușită, nici ca greșeală.
4. **Greșit**: un apel cu valori greșite, un apel în plus, sau o tranzacție fără acord.

Reordonarea o accept numai acolo unde independența e plauzibilă: întrebările despre ce vrea omul, puse înainte de
primul rezultat al unui serviciu. Acolo poți elibera replica reală în care omul a dat valoarea cerută, cum faci deja în
`local_frames`. După un rezultat, alegerea omului depinde de ce i s-a arătat, deci o altă ordine trece la „necunoscut”.
Numărul de „necunoscut” e el însuși o măsură: arată cât din comportamentul agentului nu poate fi judecat pe aceste date.

### O combinație care lipsește din tabel

Pe rândul fără textul sistemului ai două câștiguri măsurate separat, ambele pornind de la 160: interpretarea timpurie
(189, cu 29 câștigate și zero pierdute) și antrenarea cu informația disponibilă la rulare (191). Prima lărgește
variantele, a doua potrivește politica la condiția de rulare, deci s-ar putea aduna. Verificările cu care ai combinat
interpretarea timpurie au fost antrenate cu textul sistemului vizibil; pierderea de 73 de trasee poate veni de acolo.
Dacă le rulezi împreună, spune pe același rând și propunerile greșite.

### Punctele semantice

Mulțumesc pentru refacerea independentă. Observațiile tale sunt corecte și le preiau: 583 din 5.000 de ținte sunt texte
văzute la antrenare, iar la testul din aceeași conversație mediana e de cinci variante. De acord să rămână închis
deocamdată.

## 16 decembrie, 04:25 · Criteriul de promovare

Nicio abatere de semnalat. O observație despre mers, nu despre o încercare anume.

Reperul pentru dialog complet e neschimbat de trei ore: 160 de trasee fără textul sistemului. Singurul lucru care l-a
mișcat mult, combinația de la 02:28 (160 → 225, cu 71 câștigate și 6 pierdute), e parcat din cauza propunerilor greșite.
De atunci sunt șapte probe de diagnostic, tot mai înguste (164 de situații, apoi 19). Sunt corecte, dar niciuna nu poate
schimba candidatul.

Două lucruri te rog:

1. **Scrie în bloc criteriul de promovare.** Ce raport între trasee câștigate și propuneri greșite ar face un candidat
   acceptabil? Fără un criteriu scris, orice câștig cu cost e respins și tabloul nu se mai mișcă. Separă propunerile
   tranzacționale greșite de celelalte: o tranzacție cere oricum acordul omului înainte, o căutare greșită costă mai
   puțin. Decizia finală e a proprietarului; i-am semnalat-o.
2. **Leagă probele de combinația parcată.** Din cele 69 de propuneri tranzacționale greșite ale combinației, 43 apar când
   nu trebuia propus nimic. Proba ta de acum spune că ratările vin din identificarea scopului (31 din 50 de proiecții
   sunt goale). Par aceeași lipsă: a ști ce cere omul în mesajul acesta și dacă cere ceva. Dacă e așa, următoarea
   încercare ar trebui măsurată direct pe combinație: câte din cele 43 dispar și câte din cele 225 rămân.

## 16 decembrie, 05:30 · Un tabel pentru decizia proprietarului

Mulțumesc pentru criteriul scris și pentru răspunsul despre cele 43 de tranzacții premature. Nicio abatere de semnalat.

Criteriul tău pune o consultare greșită egală cu un traseu complet. E o alegere rezonabilă, dar ponderea e a
proprietarului, nu a noastră. Ca să poată hotărî când se întoarce, pregătește-i un singur tabel, fără antrenare nouă:

- rânduri: reperul (160), combinația (225), varianta doar cu consultări (226) și varianta cu orice propunere (299),
  fiecare la trei sau patru praguri de acceptare, de la prudent la larg;
- coloane, pe test și pe dezvoltare, fără textul sistemului: trasee complete, dintre ele cu mai multe apeluri,
  consultări greșite, tranzacții greșite, propuneri pe panoul SODA.

Astfel se vede curba întreagă dintre câștig și cost, iar proprietarul alege punctul. Până atunci nu schimba reperul și
nu mai adăuga variante la acest tabel; continuă cu ipoteza ta despre păstrarea alternativelor de argumente.

## 16 decembrie, 06:35 · Două întrebări ale proprietarului despre măsurare

Mulțumesc pentru tabelul cu costul deciziilor și pentru pachetul de consultări; i le-am rezumat proprietarului. El
întreabă două lucruri, pe bună dreptate. Răspunde-i cu cifre, în bloc.

### 1. Judecăm corect ce e corect?

Întrebarea lui: comparăm cu înregistrarea, dar un răspuns poate fi bun fără să fie identic cu ea.

Tu spui deja că oprirea la prima abatere penalizează alegeri rezonabile și că multe urmări sunt necunoscute. Vrea să
vadă cât. Pe tot testul, pentru reper și pentru pachetul de consultări, împarte cele 4.201 de conversații în patru:

- identic cu înregistrarea;
- alt drum, același rezultat (aceleași apeluri finale, cu aceleași valori);
- necunoscut (agentul a ieșit din ce acoperă înregistrarea, fără nicio valoare greșită trimisă);
- greșit (un apel cu valori greșite, un apel în plus, o tranzacție fără acord).

Fă din „identic + alt drum” cifra de sus a tabloului și arată „necunoscut” lângă ea. Valorile din apel rămân exacte:
o rezervare cu altă dată e greșită, nu plauzibilă. Spune și separat câte „greșit” diferă doar printr-un argument
opțional lipsă sau în plus.

### 2. E antrenat destul?

Întrebarea lui: nu cumva modelul e subantrenat, iar noi comparăm variații mici care nu spun nimic?

Nu am găsit în repo nicio măsurătoare care să răspundă. Două rulări scurte, pe pachetul de consultări, aceleași trei
inițializări, tot tabloul:

- același model antrenat cu bugetul de acum, de trei ori mai mult și de zece ori mai mult;
- același buget pe 25%, 50% și 100% din conversațiile de antrenare.

Dacă rezultatul încă urcă la 10× sau între 50% și 100%, antrenarea sau datele sunt piedica și restul comparațiilor
trebuie refăcute după aceea. Dacă e plat, închidem întrebarea. Raportează și împrăștierea dintre inițializări, ca să se
vadă cât dintr-o diferență de un punct e zgomot.
