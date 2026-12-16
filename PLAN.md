# toolVSS · Desenarea unei diagrame prin conversație

**Măsura principală este procentul de sarcini rezolvate integral.** Din toate sarcinile de test fixate înainte, câte se termină cu exact modificările cerute, fără alte modificări și cu un SVG care trece verificarea vizuală? O oprire prematură, o citire eșuată sau un desen lipsă rămân în numitor.

| Moment | toolVSS | Program simplu | Qwen4 local |
|---|---:|---:|---:|
| Înainte de exemple de desen | Nemăsurat | Nemăsurat | Nemăsurat |
| După 20 de dialoguri propuse | Nemăsurat | Nemăsurat | Nemăsurat |
| După 4.096 de dialoguri propuse | Nemăsurat | Nemăsurat | Nemăsurat |

[Regulile aprobate de proprietar](review-feedback.md#reguli-de-lucru-întâi-tot-drumul-apoi-bucățile) · [Protocol și împărțiri fixate înainte de măsurare](experiments/diagram_dialogue/protocol.md) · [Contracte](schemas/tools/drawing.sop) · [Istoricul](experiments.md) · [Planul anterior](https://github.com/ml-circuits-research/sop-wireVM/blob/45128b36787c3eeec1908797d28bab34e0bbd4e1/PLAN.md)

## Ce construim prima dată

Un editor local. Omul scrie în chat și vede în dreapta desenul actualizat. Primul pas cuprinde o sarcină întreagă, în mai multe replici. **Înainte de măsurare**, mă aștept ca învățarea din dialoguri reușite să crească proporția de desene terminate, fiindcă modelul poate învăța când să ceară o informație și cum să folosească răspunsul pentru a continua.

La întrebarea proprietarului despre volum am extins lotul înainte de primele scoruri. Mă aștept ca exemplele mai diverse să crească rezolvările integrale față de 20, inclusiv cu formulări noi. Lotul de test rămâne identic.

Exemplu propus, încă neexecutat. Desenul conține API, Cache și DB. Doar Cache este albastru.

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

**Starea actuală.** Avem [contracte propuse și verificări de structură](tools/check-drawing-contract.mjs). Editorul, verificarea vizuală și dialogurile de desen rămân de implementat. Nu continuăm experimentele SGD. Păstrăm [chatul existent](wirevm/tools/chat.py) și [lista problemelor de citire](https://github.com/ml-circuits-research/soplang-nlu/blob/main/docs/handoffs/wirevm-readers.md).

Ulterior verificăm întrebările despre desen, conversația fără editări accidentale și un tool complet nou pentru grafice la 0, 5, 20 și 100 de exemple. [Comparația sintaxă–cuvinte](experiments/service_dialogues/syntax.md) și publicarea în demo așteaptă decizii separate. Comenzile proprietarului din demo rămân test independent.

## Verificare separată pe comenzi WebMeet

Înaintea rulării, mă aștept ca programul învățat să păstreze editările anterioare mai ușor la o schimbare de culoare decât la o legătură între două obiecte numite, pe care nu a exersat-o direct. Folosim 1.124 de cereri originale în [dialoguri reconstruite](experiments/diagram_dialogue/protocol.md), separat de cele 96. Păstrăm webmeet-dataset intact.
