# Ce înseamnă o poziție în spațiul unei conversații?

Într-un labirint fizic putem spune că o poziție se află la intersecția a trei coridoare. Într-o discuție, o descriere la fel de utilă ar fi să putem spune ce operații au acum datele de care au nevoie, de unde provin acele date și care dintre operații este cerută. Același mesaj poate ajunge în intersecții diferite.

## Coordonate cu origine verificabilă

Fiecare operație disponibilă definește o mulțime de axe obligatorii și altele opționale. Numele axei este rolul din contract. Pe o axă păstrăm mai multe valori posibile și, pentru fiecare valoare, toate momentele de la care o putem recupera. O sursă poate fi o porțiune din mesaj citită prin rVSS, un parametru folosit anterior sau o informație declarată de sistem la o replică anterioară.

Scriem B(h,k) pentru mulțimea valorilor cu o sursă în istoricul h pentru rolul k. Dacă operația a cere rolurile R(a), regiunea mișcărilor pe care le putem propune este

```
M(h,a) = ∏ B(h,k)          pentru k din R(a)
         × ∏ (B(h,k) ∪ {omis}) pentru k opțional
```

O singură axă obligatorie fără suport face regiunea vidă. Numărul combinațiilor poate fi foarte mare. Păstrăm produsul sub formă de mulțimi separate. Nu enumerăm toate punctele lui. O estimare învățată alege operația și o alta ordonează valorile pentru fiecare rol. Ambele folosesc aceeași regulă pentru toate contractele. Mișcarea poate fi omisă.

Aceasta e o aproximare. Două valori pot avea fiecare o sursă, dar pot fi incompatibile între ele sau pot aparține unor intenții abandonate. Normalizarea din vocabularul de antrenare poate da o interpretare greșită unei formulări. În particular, o expresie relativă folosită în momente diferite poate avea valori diferite. Niciun martor al unei valori nu dovedește că utilizatorul a cerut operația. Predicția nu autorizează execuția.

## Două moduri de a pierde poziția

Fie G deplasarea din înregistrare, cu toate legăturile dintre roluri și valori. Putem separa exact erorile pentru deplasările pozitive.

* Dacă G lipsește din M, nicio alegere dintre opțiunile disponibile nu o poate produce. Pierderea a intervenit la proiecție, în disponibilitatea dovezilor sau în contract.
* Dacă G există în M, dar nu este aleasă, putem determina dacă s-a ratat operația sau completarea rolurilor ei.

Când uităm istoricul, unele regiuni dispar sau se micșorează. Când îl păstrăm, unele reapar, inclusiv posibilități care nu mai sunt actuale. O creștere de acoperire poate însoți o deteriorare a alegerii. De aceea contează simultan câte deplasări exacte recuperăm și câte inițiem fără corespondent în înregistrare. Comparăm și cazurile în care ambele reprezentări conțin punctul corect.

## Ce fel de generalizare se testează

După localizarea legăturilor, putem aplica o bijecție oricăror identități ale valorilor. Dacă identitățile sunt doar adrese, operația, rolurile și trimiterile la surse trebuie să rămână aceleași. Valorile propuse trebuie redenumite prin aceeași bijecție. Verificăm această proprietate la fiecare decizie. Ea nu dovedește că știm să găsim valori noi în text.

În [labirinturile cu revenire la origine](../navigation/reconstruction.md) aveam o destinație explicită și puteam încerca din nou o mișcare. În arhiva de conversații observăm câte o traiectorie. Nu putem atribui automat o consecință tuturor celorlalte mișcări. Măsurăm aici legătura dintre limbaj, poziție și următorul pas înregistrat. Două traiectorii pot fi rezonabile chiar dacă doar una apare în arhivă. În plus, a prezice fiecare pas primind de fiecare dată traseul real anterior este mai ușor decât a ajunge singur la ieșire.
