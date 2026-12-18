# Când un răspuns punctat greșit este totuși potrivit

Am comparat în orb 140 de predicții la 139 de cereri distincte din dezvoltare, pentru modelele publicate cu 66 de operații și indicii despre valori.
În eșantion, 29 din 40 de răspunsuri sociale respinse au fost plauzibile. La desen, toate cele 24 de programe diferite din cele 40 respinse au greșit editarea.
Recomand să păstrăm evaluarea efectului și să raportăm separat adecvarea replicii, starea după execuție și erorile apărute la pașii anteriori.

## Replici din catalog

Am evaluat independent răspunsurile A și B înainte să aflu care era cel cerut de etichetă. Am acceptat și reacții scurte sau generale dacă se potriveau cu ce spusese omul. La o întrebare concretă, un simplu semn de politețe nu a fost suficient. În cele 40 de ratări de catalog, starea finală a coincis de fiecare dată cu cea din exemplu.

| Model | Ambele plauzibile | Doar modelul plauzibil | Doar eticheta plauzibilă | Incert | Total |
|---|---:|---:|---:|---:|---:|
| toolVSS | 13 | 2 | 2 | 3 | 20 |
| wireVSS | 12 | 2 | 5 | 1 | 20 |
| Împreună | 25 | 4 | 7 | 4 | 40 |

- **Alternativă acceptabilă, cazul 76.** Utilizatorului îi place să refolosească lucruri vechi și astfel economisește. Răspunsul wireVSS „That sounds like fun.” și referința „That makes sense.” reacționează fiecare la câte o parte din mesaj.
- **Etichetă nepotrivită, cazul 131.** La o relatare despre o materie preferată în trecut, referința urează succes, iar wireVSS reacționează cu „That's great!”.
- **Eroare reală, cazul 101.** La vestea că mama utilizatorului e grav bolnavă și internată, toolVSS răspunde „That's great!”.
- **Eroare acceptată de test, cazul 40.** Întrebat dacă se simte singur, wireVSS reproduce „I am a virtual assistant.”. Răspunsul ocolește întrebarea. Două dintre cele 20 de reușite de catalog citite ca verificare, câte una per model, au avut răspunsuri inadecvate.

### De unde vin diferențele

[Inventarul](catalogue.json) cuprinde toate cele 2.100 de cereri de catalog din 20.604 de dezvoltare. Dintre ele, 1.650 provin din SODA, 426 din exerciții, 17 din generare și 7 din CLINC. Fiecare este prezentată singură, în primul schimb. Dintre 2.084 de texte distincte, 14 au primit mai multe intenții pentru același text, în total 30 de cereri. Diversitatea intențiilor poate fi justificată, mai ales când lipsește dialogul inițial.

[Catalogul](../../../worlds/editor/replies.sop) are 197 de formulări în 42 de grupuri, dintre care 32 au variante. [Executorul](../../../browser/editor-vm.mjs) selectează prima formulare la primul schimb. Ambele note din [evaluator](../../compare/scoring.mjs) cer aceeași alegere a grupului. Două intenții diferite și potrivite pot astfel produce un eșec.

[Generatorul](../../editor/speech.py) preia intenția arhivată. Pentru conversația socială, aceasta derivă din reacția observată. Pentru întrebările despre asistent, [regulile istorice](../../../archive/experiments/e56_policy/extra.py) folosesc și potrivirea unor cuvinte. De exemplu, întrebarea de unde a sosit o mașină e etichetată ca întrebare despre locația asistentului.

După încheierea probei oarbe am verificat [toate cele 34 de mesaje SODA de dezvoltare marcate ca întrebări despre asistent](persona.csv). Am citit mesajul și proprietatea cerută de etichetă, apoi am verificat predicțiile. În 12 cazuri mesajul cerea acea proprietate, în 21 cerea altceva, iar într-un caz interpretarea era incertă. **Pe cele 21 de etichete nepotrivite, toolVSS a obținut 19 succese stricte, iar wireVSS 20.** Acest diagnostic vizează deliberat un singur grup de etichete. Nu se adună la rezultatele oarbe.

## Când operațiile lasă o altă stare

| Domeniu și model | Ratate strict | Stare deja diferită la început | Aceleași apeluri în stare deja diferită | Apeluri diferite |
|---|---:|---:|---:|---:|
| Dialog structurat · toolVSS | 20 | 16 | 8 | 12 |
| Dialog structurat · wireVSS | 20 | 15 | 8 | 12 |
| Desen · toolVSS | 20 | 5 | 3 | 17 |
| Desen · wireVSS | 20 | 13 | 13 | 7 |

**Dialog.** Din 40 de răspunsuri, 19 au părut plauzibile la citire, 20 nepotrivite și unul incert. În toate cele 19 cazuri plauzibile, starea finală era diferită. În cinci dintre ele, cu stări inițiale egale, modelul a greșit tipul entității. De exemplu, în cazul 26, la „Your trainer is named Luke.”, wireVSS confirmă exact „My trainer’s name is Luke.”, dar la `tool.frame-link` a ales `kind.object` pentru antrenor. Numele s-a salvat corect.

**Desen.** După dezvăluirea cheii am verificat pe obiectele din desen [toate cele 24 de editări cu apeluri diferite](effects.csv). Opt au fost refuzate pentru că foloseau același obiect de două ori, 12 au ales altă săgeată, iar celelalte patru au greșit un capăt de săgeată, perechea ori operația. În cazul 107, ambele texte spuneau „reverse.”. wireVSS a inversat Notify → Click, deși se ceruse Notify → Open.

**Propagare.** În 16 din cele 40 de ratări de desen și în 16 din cele 40 de dialog, apelurile și identificatorii coincideau cu referința, iar starea era deja diferită. De exemplu, în cazul 12, wireVSS selectează corect Bridge după ce a atribuit ziua de vineri lui „on” în loc de „lecture”. Scorul cere ca întreaga stare verificată să coincidă. Același identificator poate arăta spre obiecte diferite după o eroare. Prin urmare, frecvențele indică unde se poate propaga o eroare, fără a certifica fiecare acțiune curentă ca bună.

## Limite

[Protocolul](PROTOCOL.md) fixează selecția și criteriile. Un singur agent a dat verdictele, fără vot uman. Straturile au fost echilibrate intenționat. Proporțiile sunt descriptive pentru aceste eșantioane și nu permit recalcularea scorului global. Nu am reetichetat datele, rulat antrenări ori consultat testul sau panoul de confirmare.

## Reproducere

Comenzi din rădăcina sop-wireVM, cu mediul de evaluare al modelelor publicate. Variabila `R` indică directorul cu cele două fișiere complete de dezvoltare `toolVSS-own.jsonl` și `wireVSS-own.jsonl`, produse de `experiments/references/report.py own`. Comenzile de mai jos citesc predicțiile existente și nu pornesc o evaluare nouă.

```sh
source experiments/diagram_dialogue/env.sh
export PYTHONPATH="experiments/editor:experiments/compare:$PYTHONPATH"
export R="$(realpath "$DR")/references-round"
A=experiments/references/labels
python "$A/catalogue.py"
python "$A/audit.py" blind 1 140
python "$A/audit.py" reveal
python "$A/persona.py"
```

`blind.csv` conține notele pentru A și B, fixate înainte de dezvăluirea cheii. `verdicts.csv` le leagă de identificatorul cererii, model, sursă și rezultat. Se poate consulta starea inițială a unui desen prin `python "$A/audit.py" board INDICE`. Comanda `reveal` verifică cele două populații, etichetele comune, numărul de succese și dimensiunea fiecărui lot, apoi reface tabelul de verdicte. Nici transcripturile complete, nici stările intermediare nu sunt republicate aici.

Pentru cazul 107, comanda `python "$A/audit.py" calls 107` arată cele două programe și `python "$A/audit.py" board 107` arată desenul inițial. Pentru lista de întrebări despre asistent, `python "$A/persona.py" show` reproduce ordinea din `persona.csv`. Toate notele manuale sunt păstrate în aceste fișiere CSV. Scripturile verifică și agregă notele, fără a pretinde că pot deduce plauzibilitatea din program.
