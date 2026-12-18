# Review independent pentru SimulatedConversation

Întrebarea este dacă un model local poate învăța următorul apel corect din cererea curentă și firele publice. Verificăm ce a făcut asistentul la fiecare pas, inclusiv când a ajuns în cele din urmă la destinație. Pilotul rămâne în afara antrenării și a evaluării modelelor.

## Ce verificăm întâi

1. Citește doar cererile și stările din prima vedere. Pentru fiecare ID notează efectele acceptabile, ce trebuie să rămână neschimbat și eventualele clarificări justificate. Poți admite mai multe programe care au același efect. Păstrează aceste judecăți înainte de a deschide traseele.
2. Deschide a doua vedere și urmărește fiecare sesiune în ordine numerică a turelor. Compară ce s-a cerut, apelurile, efectul verificabil și răspunsul. Separă omul simulat care își schimbă rolul, citirea greșită, lipsa informației publice, lipsa unei operații, alegerea greșită și un obiectiv final prea permisiv. Marchează ce rămâne incert.
3. Pentru fiecare reparație, verifică dacă informația folosită era vizibilă și pentru politica locală. După o respingere, apiLLM poate vedea eroarea în prompt, în timp ce firele publice pot rămâne identice. Urmărește dacă același set de fire ar avea etichete incompatibile. O încercare refuzată sau anulată nu devine automat exemplu pozitiv.
4. Identifică ce situații lipsesc din datele locale de antrenare. Propune cea mai mică schimbare de simulator care merită verificată și un test independent pe sesiuni întregi, cu același buget de antrenare. Include corecturi, pronume și reveniri la subiect.

Raportează separat câte cereri pot fi învățate integral, câte numai parțial, câte trebuie excluse și câte au nevoie de clarificări la review. Dă exemple prin modul, sesiune, tură și pas. Nu schimba datele și nu porni antrenări.

## Reproducere

Folosește [cele trei module publicate](https://github.com/ml-circuits-research/sop-llm-dataset/tree/82717b841f2b0cb20049879309fe83e22afd18b8/dataset/assistant). Din rădăcina sop-wireVM, cu repo-ul de date alături, ai nevoie doar de Python 3. Fișierele rezultate sunt temporare.

```sh
D=../sop-llm-dataset/dataset/assistant
set -- "$D/simulated-conversation-v1" "$D/simulated-conversation-sol-v1" "$D/simulated-conversation-terra-v1"
P=experiments/simulated_conversation/review.py
OUT=$(mktemp -d)
echo "$OUT"
python3 -B "$P" summary "$@"
python3 -B "$P" requests "$@" > "$OUT/requests.json"
# Notează verdictul așteptat pentru fiecare ID înainte de comanda următoare.
python3 -B "$P" traces "$@" > "$OUT/traces.json"
```

Prima vedere grupează cererea și circuitul public inițial identice. Catalogul este comun. În a doua vedere, cheia este modul/sesiune/tură, iar `request` duce la prima vedere. Pentru detaliul exact al unei decizii, folosește `contexts.public_before` din modulul de date, după sesiune, tură și pas. Scopurile private rămân în `objectives`, separat de ambele vederi. Verifică [implementarea](README.md) și [verificatorul scopurilor](outcome.mjs) după evaluarea independentă.

În edițiile de la revizia indicată s-au păstrat 5 dintre cele 15 încercări. Sunt 40 de cereri și 35 de combinații distincte de text și circuit inițial. Executorul a confirmat 33 de tranzacții, dintre care 4 după o reparație. Cele 169 de decizii includ 69 de apeluri acceptate, 33 de închideri confirmate, 66 de refuzuri și un apel acceptat apoi anulat. Aceste numere verifică citirea datelor. Calitatea etichetelor rămâne de evaluat.
