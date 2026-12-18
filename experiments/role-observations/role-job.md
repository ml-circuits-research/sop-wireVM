# Comparația cu observații despre roluri

Pornim de la aceeași inițializare ca modelele `twice` cu sămânța 731 și adăugăm indicii publice cu surse despre valorile din cerere.
Verificarea pe CPU a trecut pentru ambele politici. Cele 20.604 de cereri de dezvoltare sunt aliniate cu rezultatele publicate ale martorilor.
Jobul rămâne separat de distribuție. Calitatea noii variante se poate măsura numai după antrenare.

## Ce se păstrează

[Intrarea verificată](training-input.md) provine din aceleași circuite și are aceleași ținte, operații, domenii de argumente și ordine a loturilor. Sunt 904.035 de prezentări ponderate la fiecare trecere. În timpul evaluării [adaptorul](evaluate-roles.mjs) activează același observator înaintea primei alegeri. Doar executorul JavaScript furnizează starea la următoarea cerere.

[Martorii](control-roles.json) rămân nemodificați în `$R/seed-731/twice-{toolVSS,wireVSS}`. Ambele politici au ales trecerea a patra pe dezvoltare. toolVSS a rezolvat 14.897 de cereri din 20.604 și wireVSS a rezolvat 16.576. Acestea sunt scorurile stricte de comparație.

[Inițializarea](role_parity.py) reface pe CPU parametrii inițiali ai martorului, verifică amprenta lor și copiază fiecare vector inițial după codul rolului. Cele 263 de roluri ale referințelor devin 267. Cele patru roluri noi au fiecare doi vectori de 192 de componente, în total 1.536 de parametri noi. Inițializarea continuă seria aleatoare originală pentru aceste opt rânduri. O verificare respinge vectorii duplicați. Nu se încarcă greutăți antrenate pentru inițializare.

[Antrenarea](fit_roles.py) folosește direct `Fit.pass_once`, `References.batch`, `loss`, `rate` și `Fit.collect`. Ambii candidați pornesc de la zero, AdamW, același lot de până la 256 de cereri, 300 de pași de încălzire, apoi scăderea cosinus pe 14 treceri și același minim de 12%. Vârfurile sunt 0,0016 pentru toolVSS și 0,0008 pentru wireVSS. La prima stagnare sau scădere a numărului de reușite stricte autonome pe întreaga dezvoltare se păstrează trecerea anterioară, independent pentru fiecare politică. Cele 14 treceri descriu programul ratei, fără să impună oprirea la 14.

Exportatorul înghețat scrie mereu identificatorul ediției originale. De aceea salvarea inițială stă într-un director temporar privat. Înainte de publicarea atomică a unei treceri în directorul experimentului se înlocuiește exclusiv identificatorul ediției. Se verifică identitatea octeților tuturor tensorilor, lista de roluri și noua amprentă. După întrerupere, reluarea cere aceleași surse, intrări, greutăți, ordine și stare a optimizatorului. O trecere neterminată se reia de la începutul ei.

[Evaluatorul](score_roles.py) folosește funcția comună `ordinary` din [scoring.mjs](../compare/scoring.mjs), pe dezvoltare. Argumentul ei de afișare `'test'` solicită și coloana de conținut. Singura sursă pentru selecție este `tests('typed','dev')`. Sesiunile se execută în ordine cu starea fiecărui model. Cererile de context se execută și se exclud din scor. La fiecare trecere se verifică întreaga populație după identitatea sesiunii, tură, text și domeniu. Se raportează și conținutul, câștigurile și regresiile pe cereri identice, pe desen, dialog, catalog, suplimente și după prima operație din programul de referință.

## Verificare locală fără GPU

Din rădăcina depozitului, după [pregătirea datelor](training-input.md), cu aceleași artefacte locale de control și aceeași distribuție pentru verificare, rulează următoarea comandă.

```bash
source ~/nlp-venv/bin/activate
bash experiments/role-observations/role-job.sh "$VIRTUAL_ENV" --preflight
```

Rezultate pe CPU în aproximativ 30 de secunde, pe mașina de pregătire.

| Verificare | toolVSS | wireVSS |
| --- | ---: | ---: |
| Decizii cu aceleași operații și aceleași alegeri de argumente în PyTorch și JS/Wasm | 42/42 | 42/42 |
| Măști de argumente JS identice cu cele comparabile în PyTorch | 42/42 | 42/42 |
| Eroare numerică maximă | 1,491 × 10⁻⁶ | 1,431 × 10⁻⁶ |
| Cereri cu verdict identic pe aceleași greutăți de control, între cele două evaluatoare | 103/103 | 103/103 |
| Cereri executate separat pe intrarea nouă cu greutăți inițiale | 103 | 103 |
| Înregistrări de dezvoltare aliniate cu traseul de control | 20.604/20.604 | 20.604/20.604 |

Cele 103 cereri provin din 32 de sesiuni de antrenare, dintre care 4 cereri sunt de context. Verificarea numerică folosește alte 12 cereri de antrenare cu ipoteze publice, câte trei de fiecare lungime între două și cinci decizii. Numărul de cereri executate în această verificare include refuzurile. Proba măsoară compatibilitatea calculului și a notării. Nicio alegere de model nu rezultă din ea.

## Lansare prin pworker

[Declarația](../../workflows/jobs/wirevm-roles.md) folosește lansatorul exclusiv, verificarea resurselor și supravegherea progresului din pworker. Planificarea nu pornește antrenarea.

```bash
source ~/nlp-venv/bin/activate
export PWORKER_HOME="$(realpath ../.pworker-home)"
cli=../external/Ploinky-Worker/bin/pworker.mjs
opts=(--kinds "$PWD/workflows/jobs" --kind wirevm-roles --name wirevm-roles-731
      --param "root=$PWD" --param "venv=$VIRTUAL_ENV")
node "$cli" gpu-job plan "${opts[@]}"
```

După aprobarea lansării, din aceeași consolă se folosește comanda următoare.

```bash
node "$cli" gpu-job submit "${opts[@]}"
```

Înaintea primei actualizări, jobul compară loturile reale de pe GPU cu JS/Wasm. Un eșec împiedică antrenarea. Raportul final va fi în `$R/role-observations/twice-731/completed.json`, cu selecțiile pe ambele politici. Fiecare trecere are fișierele proprii în `roles-twice-<model>/<trecere>/`. La cinci treceri pentru fiecare politică estimarea este de 75–95 de minute după pornirea efectivă. Martorii au consumat împreună circa 64 de minute doar în buclele de antrenare. Evaluarea pe CPU se poate suprapune parțial peste antrenarea celeilalte politici. Durata reală depinde de numărul de treceri și de încărcarea mașinii.

Au fost verificate local declarația pworker, intrările, refuzul salvărilor vechi și calea CPU. Rămân de verificat la execuția jobului inițializarea CUDA, reluarea optimizatorului pe GPU și rezultatele autonome pe dezvoltare. Niciun model lingvistic sau serviciu extern nu este implicat în antrenare ori în evaluare.
