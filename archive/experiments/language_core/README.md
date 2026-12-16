# Ce depinde de vocabular și ce putem învăța despre relații

Am scos pe rând indiciile din cele două liste, apoi am încercat să le învățăm din apeluri. Separat, am ascuns replicile sistemului.<br>
Din 545 de trasee complete pe test, fără liste obținem 508 în total. Fără textul sistemului supraviețuiesc 153 dintre cele 545 și apar 7 reușite diferite.<br>
Păstrăm politica inițială pentru cercetare. Merită învățate relațiile care rezistă la schimbarea cadrului. Numărarea asocierilor brute confundă adesea sensul cu o coincidență.

[Protocol](protocol.md) · [Scoruri](results.json) · [Fără sistem](hidden.json) · [Învățare](induction.md) · [Inventar rezultat](learned.json) · [Transfer](transfer.json) · [Date și atribuire](https://github.com/ml-circuits-research/sop-llm-dataset/blob/41ecf311/dataset/toolVSS/DISCOURSE.md#language-core-and-suppressed-system-speech)

## Ce rămâne dacă eliminăm sistemul din înregistrare

| Panou | Inițial | Rămân aceleași | Cu un apel | Cu mai multe | Noi | Total fără text |
|---|---:|---:|---:|---:|---:|---:|
| Dezvoltare | 326 | 73 | 57/65 | 16/261 | 4 | 77 |
| Test | 545 | **153** | 135/264 | **18/281** | 7 | 160 |

Am păstrat pozițiile vorbitorilor. Textul și firele sistemului sunt ascunse de la început. Politica primește operația proprie și rândurile brute înregistrate numai după o potrivire exactă. Primul apel omis, suplimentar sau eronat oprește traseul. Dintre cele 392 de trasee pierdute pe test, 374 se opresc prin omisiune, 14 prin metodă greșită, 3 prin apel suplimentar și unul prin argumente greșite.

Răspunsurile utilizatorilor rămân cele înregistrate, uneori la întrebări devenite invizibile. Pierdem și întrebările, și confirmările, și indicarea rezultatului discutat. Nu putem atribui diferența unei singure cauze sau extrapola la un dialog autonom. O verificare mai apropiată de scop cere ca politica să formuleze propria întrebare, să păstreze rolul vizat și să lege răspunsul de acel rol. [Rulare](hidden.py) · [Intersecție cu reușitele inițiale](overlap.py).

## Cât din rezultat depinde de datele scrise de mână

[Politica de referință](../joint_transition/method.md) folosește aceiași parametri, aceleași lecturi rVSS, aceleași propuneri de metode și același reper calendaristic. Recalculăm valorile afectate, completitudinea și decizia. Cu toate grupurile active, fiecare propunere și fiecare alegere trebuie să coincidă cu originalul. Testăm dependența directă în timpul folosirii modelului. Ponderile și tabelele anterioare au putut beneficia de liste la pregătire. Oprirea listelor nu elimină această influență. Ambele panouri erau deja cunoscute.

* **Apeluri** numără apelurile locale cu metoda și toate argumentele exacte. **Greșite** numără propunerile locale eronate, inclusiv pe pași fără apel. Mai puține sunt preferabile.
* **Secvențe** cere toate alegerile locale corecte după intrare, condiționat de istoricul înregistrat. **Trasee** cere toate apelurile exacte de la început, la momentul potrivit, fără apeluri în plus, inclusiv la schimbarea serviciului.
* **Intrări noi** numără traseele complete care încep pe un identificator de serviciu absent la antrenare. **Apeluri noi** numără operațiile exacte pe asemenea servicii, indiferent de primul serviciu. Un serviciu nou poate folosi cuvinte și domenii cunoscute.
* Fiecare rând pornește de la politica întreagă. `without_` elimină întregul grup indicat. `no_service_` elimină numai termenii de serviciu din acel grup. `no_compounds` scoate doar cele patru cuvinte compuse. `no_service` elimină și compusele. `none` scoate toate grupurile, inclusiv semnalul de negație contractată. `closed` păstrează numai nucleul propus. Rândurile învățate sunt explicate mai jos.

### Test

| Variantă | Apeluri | Greșite ↓ | Secvențe | Trasee | Intrări noi | Apeluri noi |
|---|---:|---:|---:|---:|---:|---:|
| `Numitor` | 3678 | 33219 | 2594 | 4201 | 3027 | 9669 |
| `full` | 2176 | 720 | 899 | 545 | 304 | 3339 |
| `none` | 1855 | 862 | 755 | 508 | 264 | 2905 |
| `closed` | 2007 | 778 | 823 | 520 | 279 | 3100 |
| `no_compounds` | 2176 | 720 | 899 | 545 | 304 | 3339 |
| `no_service` | 2176 | 720 | 899 | 541 | 300 | 3326 |
| `without_yes` | 2129 | 745 | 880 | 538 | 297 | 3292 |
| `without_no` | 2175 | 720 | 899 | 545 | 304 | 3338 |
| `without_accept` | 2062 | 774 | 847 | 536 | 295 | 3225 |
| `without_revise` | 2179 | 718 | 900 | 545 | 304 | 3342 |
| `without_negate` | 2073 | 829 | 844 | 548 | 298 | 3232 |
| `without_confirm` | 2176 | 720 | 899 | 545 | 304 | 3339 |
| `without_offer` | 2130 | 720 | 882 | 541 | 300 | 3293 |
| `without_units` | 2176 | 720 | 899 | 542 | 301 | 3307 |
| `without_tens` | 2176 | 720 | 899 | 545 | 304 | 3339 |
| `without_money` | 2176 | 720 | 899 | 545 | 304 | 3339 |
| `without_quantity` | 2160 | 715 | 887 | 542 | 301 | 3323 |
| `without_generic` | 2176 | 720 | 899 | 545 | 304 | 3339 |
| `without_reference` | 2176 | 718 | 899 | 538 | 300 | 3334 |
| `without_before` | 2177 | 718 | 899 | 545 | 304 | 3339 |
| `without_next` | 2175 | 721 | 899 | 542 | 303 | 3334 |
| `without_after` | 2176 | 720 | 899 | 541 | 301 | 3336 |
| `without_next_week` | 2176 | 720 | 899 | 544 | 303 | 3337 |
| `without_following` | 2176 | 720 | 899 | 544 | 303 | 3338 |
| `without_current` | 2163 | 725 | 891 | 507 | 282 | 3278 |
| `without_month` | 2163 | 725 | 891 | 507 | 282 | 3278 |
| `without_of` | 2176 | 720 | 899 | 546 | 305 | 3340 |
| `without_lower` | 2176 | 720 | 899 | 528 | 287 | 3268 |
| `without_upper` | 2176 | 720 | 899 | 528 | 287 | 3268 |
| `without_uncertain` | 2177 | 719 | 900 | 546 | 305 | 3341 |
| `without_contraction` | 2163 | 733 | 893 | 545 | 304 | 3326 |
| `no_service_lower` | 2176 | 720 | 899 | 541 | 300 | 3326 |
| `no_service_upper` | 2176 | 720 | 899 | 541 | 300 | 3326 |
| `no_service_generic` | 2176 | 720 | 899 | 545 | 304 | 3339 |
| `learned` | 2009 | 845 | 821 | 521 | 273 | 3055 |
| `combined` | 2149 | 715 | 891 | 525 | 283 | 3204 |
| `learned_order` | 2185 | 721 | 907 | 533 | 291 | 3281 |
| `replace_service` | 2185 | 721 | 907 | 546 | 304 | 3339 |
| `transferred` | 2185 | 721 | 907 | 546 | 304 | 3339 |
| `reversed` | 2176 | 730 | 899 | 528 | 287 | 3268 |

### Dezvoltare

| Variantă | Apeluri | Greșite ↓ | Secvențe | Trasee | Intrări noi | Apeluri noi |
|---|---:|---:|---:|---:|---:|---:|
| `Numitor` | 2770 | 18837 | 1883 | 2482 | 1141 | 3411 |
| `full` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `none` | 1713 | 403 | 737 | 285 | 117 | 1427 |
| `closed` | 1727 | 397 | 747 | 298 | 126 | 1440 |
| `no_compounds` | 1751 | 397 | 766 | 303 | 131 | 1464 |
| `no_service` | 1751 | 397 | 766 | 303 | 131 | 1464 |
| `without_yes` | 1747 | 397 | 770 | 324 | 129 | 1460 |
| `without_no` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `without_accept` | 1741 | 401 | 766 | 321 | 126 | 1454 |
| `without_revise` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `without_negate` | 1750 | 393 | 773 | 334 | 134 | 1466 |
| `without_confirm` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `without_offer` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `without_units` | 1751 | 397 | 773 | 323 | 130 | 1460 |
| `without_tens` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `without_money` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `without_quantity` | 1731 | 392 | 759 | 324 | 130 | 1444 |
| `without_generic` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `without_reference` | 1749 | 400 | 773 | 319 | 127 | 1460 |
| `without_before` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `without_next` | 1749 | 398 | 771 | 325 | 131 | 1463 |
| `without_after` | 1749 | 399 | 772 | 325 | 131 | 1464 |
| `without_next_week` | 1749 | 399 | 772 | 324 | 130 | 1462 |
| `without_following` | 1750 | 398 | 772 | 325 | 130 | 1464 |
| `without_current` | 1736 | 407 | 754 | 299 | 123 | 1452 |
| `without_month` | 1736 | 407 | 754 | 299 | 123 | 1452 |
| `without_of` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `without_lower` | 1751 | 397 | 766 | 303 | 131 | 1464 |
| `without_upper` | 1751 | 397 | 766 | 303 | 131 | 1464 |
| `without_uncertain` | 1753 | 396 | 774 | 329 | 133 | 1466 |
| `without_contraction` | 1751 | 396 | 773 | 327 | 131 | 1464 |
| `no_service_lower` | 1751 | 397 | 766 | 303 | 131 | 1464 |
| `no_service_upper` | 1751 | 397 | 766 | 303 | 131 | 1464 |
| `no_service_generic` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `learned` | 1726 | 389 | 756 | 328 | 132 | 1442 |
| `combined` | 1733 | 391 | 760 | 325 | 132 | 1445 |
| `learned_order` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `replace_service` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `transferred` | 1751 | 397 | 773 | 326 | 131 | 1464 |
| `reversed` | 1751 | 397 | 773 | 303 | 131 | 1464 |

### Cum se citesc diferențele

Fără niciun grup pierdem 49 de trasee și recuperăm 12 pe test. Efectele nu se adună. Atât eliminarea lui `current`, cât și eliminarea lui `month` dau 507 trasee, deoarece aceeași construcție calendaristică cere ambele cuvinte. Scoaterea negației pare să ajute dacă privim doar traseele, de la 545 la 548, dar propunerile locale greșite cresc de la 720 la 829.

## Ce e general și când au apărut termenii

Un [singur fișier](../../worlds/dialogue/language-core.csv) păstrează ordinea și proveniența celor două liste. Clasificarea de mai jos e o propunere revizuibilă.

* `closed` acoperă polaritatea minimă, numerele de bază, operatorii calendaristici și o convenție de tokenizare. Sunt specifice limbii engleze și independente de serviciu.
* `open` reține sinonime, indicii de acceptare și revizuire, exprimări ale cantității și ale ordinii. Sensul depinde de context. O afirmație precum „perfect” nu autorizează automat o operație.
* `compound` cuprinde pickup, dropoff, checkin și checkout. `service` include arrival, depart, departure, return, trip și bus. Toate sunt tratate drept vocabular de domeniu în comparația principală.

Ambele liste au apărut **după** inspectarea erorilor pe dezvoltare și test. [Protocolul inițial](../argument_sources/protocol.md) consemnează explicit expunerea și revizia pe dezvoltare. Istoricul identifică [lista pentru argumente](https://github.com/ml-circuits-research/sop-wireVM/blob/712d867c/worlds/dialogue/argument-language.csv) și [lista pentru intrare](https://github.com/ml-circuits-research/sop-wireVM/blob/641b0b6a/worlds/dialogue/entry-signals.csv). Nu pot stabili pentru fiecare cuvânt dacă a venit dintr-o eroare anume. Rezultatele sunt exploratorii.

Pe test scoaterea celor patru compuse lasă scorurile neschimbate. Pe dezvoltare costă 23 de trasee, toate cu serviciul inițial cunoscut. Eliminarea lui trip și bus nu schimbă niciunul dintre cei șase indicatori pe vreun panou. Fără toți termenii de domeniu, pe test scădem de la 304 la 300 de trasee cu serviciu inițial nou și de la 3.339 la 3.326 de apeluri exacte pe servicii noi. Nu avem dovada că serviciile noi folosesc un vocabular independent.

## Ce a învățat numărarea

Am folosit numai cele 16.142 de dialoguri de antrenare cu 50.623 de operații, contractele și lecturile existente. Am dat algoritmului clasele de relații căutate și reperul calendaristic. Fiecare asociere cere sprijin în două jumătăți de antrenare. [Metodă](induction.md) · [Cod](induce.py).

* `learned` folosește doar termenii rezultați din vot. Găsește one, two, three, four, today și indicii de ordine. Asociază greșit restaurant cu 2, produce 456 de indicii de confirmare și nu recuperează grupurile de negație sau revizuire. Ajunge la 521 de trasee pe test și la 845 de propuneri locale greșite.
* `combined` adaugă voturile la nucleul închis. Păstrează expresia compusă pentru decalajul de două zile și dă prioritate numerelor din nucleu. Are 525 de trasee. `learned_order` înlocuiește doar vocabularul direcțiilor cu termenii învățați din numele câmpurilor.
* `replace_service` scoate termenii manuali de domeniu și readaugă direcțiile învățate lângă termenii generali. `transferred` scoate și ambele grupuri manuale de ordine. Învață direcția din numele și descrierile câmpurilor de antrenare. Ambele obțin 546 de trasee pe test și 326 pe dezvoltare. Pe test apare în plus o propunere tranzacțională greșită, de la 801 la 802 în toate prefixele. Nu adoptăm schimbarea.
* `reversed` inversează direcțiile din `transferred` și coboară la 528 de trasee pe test. Ordinea are un efect, dar îmbunătățirea față de politica inițială este de un singur traseu.

### Cât de generală e relația învățată

În operațiile cu două date diferite, ordinea valorilor oferă eticheta. Eliminăm din fiecare parte cuvintele comune celor două roluri. Învățăm ce indicii apar la limita inferioară și la cea superioară. La aplicare vedem doar numele câmpurilor. [Protocol](transfer.md) · [Voturi și controale](direction.json).

Cunoscând perechea de câmpuri, am ordonat corect 902 cazuri pe dezvoltare, 494 de cazuri familiare pe test și 908 din 908 apariții ale **unei singure perechi noi**, start_date și end_date. Indiciile start și end existau în descrieri. Dacă eliminăm din antrenare pe rând fiecare dintre cele trei familii de perechi, algoritmul se abține în toate cele 1.204, 2.736 și 3.146 de cazuri respective. Transferul depinde de punți lexicale. Nu am demonstrat că înțelege ordinea când dispar și acele punți.

## Ce înseamnă schimbarea cadrului

Pe [proba de calendar](frames.md), o formulare relativă trebuie să se miște odată cu reperul, iar o dată explicită trebuie să rămână pe loc. Sunt eligibile numai primele operații cu o singură dată directă recunoscută din cuvintele utilizatorului și deja verificată față de înregistrare. Măsurăm întregul apel, inclusiv metoda și argumentele suplimentare.

| Panou | Cazuri | Inițial | Dată explicită | Relativ cu +7 zile | Explicit cu +7 zile | Reușite în toate patru |
|---|---:|---:|---:|---:|---:|---:|
| Dezvoltare | 21 | 12 | 12 | 12 | 12 | 12 |
| Test | 38 | 18 | 18 | 18 | 18 | 17 |

Toate reformulările au fost citite. Pe test o dată explicită recuperează un caz și pierde altul. Mutarea reperului cu șapte zile nu schimbă statutul de corectitudine al vreunui apel pentru aceeași formulare. Un eșec în toate variantele nu dovedește consistența operației. Testăm calendarul programat din politica întreagă. Nu estimăm acoperirea temporală în general. [Rezultate](frames.json).

**Limita importantă a probei** este că șapte zile păstrează ziua săptămânii. Reperul folosit la numărare era vineri, 1 martie 2019. În 309 din 337 de dialoguri relevante pentru Saturday valoarea observată a fost la un decalaj de o zi. Tabelul învățat interpretează Saturday ca un decalaj fix de o zi. Am verificat ulterior toate coliziunile între cuvintele învățate pentru decalaje directe și zilele din calendar. Aceasta este singura. La mutarea reperului prin cele șapte zile, interpretarea învățată respectă ziua cerută doar o dată din șapte, apoi coincide din nou după o săptămână. Testul folosește regula calendaristică existentă pentru o zi izolată, inclusiv ziua curentă. [Control ulterior](clock_aliases.py) · [Rezultate](clock_aliases.json).

Un concept devine util când prezice ce se schimbă la schimbarea reperului. Două ipoteze care dau aceeași valoare azi pot cere acțiuni diferite mâine. Pentru fiecare observație putem păstra tipul, sursa, reperul local, relația, valoarea calculată și alternativele. O legătură între două cadre are nevoie de un reper comun verificabil. Fără o observație care distinge ipotezele, rămânem cu ambiguitatea.

## Regula propusă pentru nucleu

Permitem manual numai clase mici, enumerate și independente de serviciu, convenții de segmentare, unități și operații formale asupra tipurilor. Cerem o definiție verificabilă și pentru transformarea inversă sau pentru efectul unei schimbări de reper, acolo unde există. Vocabularul de domeniu și sinonimele deschise au nevoie de o sursă declarată, de dovezi de transfer și de o posibilitate de abținere. Încadrarea într-o categorie nu este o permisiune de a acționa.

[Fișierul comun](../../worlds/dialogue/language-core.csv) marchează explicit grupurile din afara nucleului. Le păstrăm pentru reproducere și pentru comportamentul actual. [Testul](../../tests/test_language_core.py) verifică listele literale noi în modulele Python din wirevm/tools, unele încărcări de fișiere și antete de vocabular noi sub worlds/dialogue. Colecțiile istorice din alte module sunt inventariate prin amprente. Verificarea statică nu poate detecta orice construcție dinamică. Cele două secțiuni reconstruiesc exact octeții verificați în rapoartele vechi.

## Reproducere

Din rădăcina sop-wireVM cu [mediul anterior](../joint_transition/README.md#reproduction) și depozitul de date alături. Verificarea recalculează indicatorii din fișierele publicate. Regenerarea necesită arhiva, cititoarele, ponderile și proiecțiile externe de la comparația anterioară.

```bash
source experiments/language_core/env.sh
for study in overlap score_core score_transfer score_frames clock_aliases
do
    python "$NUC/$study.py" --verify || exit 1
done
```

```bash
source experiments/language_core/env.sh
python "$NUC/hidden.py"
python "$NUC/overlap.py"
python "$NUC/project.py"
python "$NUC/interventions.py"
TRAJECTORY_READER=spacy-direct WIREVM_CACHE="$F/cache" python "$NUC/induce.py"
python "$NUC/interventions.py" --learned
python "$NUC/score_core.py"
python "$NUC/transfer.py"
python "$NUC/score_transfer.py"
python "$NUC/frames.py"
python "$NUC/score_frames.py"
python "$NUC/clock_aliases.py"
```
