# Cum aleg cele trei modele apelurile de desen și dialog

**toolLLM rezolvă cele mai multe cereri pe testul comun.** La reformulări, diferența față de wireVSS rămâne incertă. Pentru mutări precise și redimensionări cu mouse-ul, folosește Direct. Modelele pierd distanța în descrierile relative ale gesturilor.

[Protocol stabilit înainte de antrenare](protocol.md) · [Date comune](https://github.com/ml-circuits-research/sop-llm-dataset/tree/f6a3168a8411a9848c586544add64898fca03922/dataset/assistant/editor-v1) · [Toate cifrele și intervalele](comparison.json) · [30 de exemple anonimizate pentru evaluare](blind.md) · [Demo](https://ml-circuits-research.github.io/nlu-demo/)

## Ce am măsurat

Fiecare model primește aceeași cerere, aceeași tablă inițială și cel mult 12 apeluri pe replică. În continuarea sesiunii fiecare vede consecințele propriilor decizii. Evaluatorul verifică ce s-a întâmplat cu obiectele, săgețile, selecția, întrebările în așteptare și numele. Acceptă secvențe diferite care au același efect. La consultări verifică răspunsul instrumentului. La conversație compară categoria replicii cu o etichetă aproximativă. Un refuz contează ca eșec.

| Ce numărăm | Din câte | [toolVSS](toolVSS-test-report.json) | [wireVSS](wireVSS-test-report.json) | [toolLLM](toolLLM-test-report.json) |
|---|---:|---:|---:|---:|
| Cereri rezolvate | 8.137 | 7.031 (86,4%) | 7.244 (89,0%) | 7.663 (94,2%) |
| Sesiuni corecte la fiecare pas | 7.623 | 6.517 | 6.730 | 7.149 |
| Tablă corectă după cererea de editare | 4.678 | 4.415 | 4.508 | 4.671 |
| Cereri cu mai multe apeluri, rezolvate | 1.783 | 1.568 | 1.655 | 1.777 |
| Din acestea, cereri ce folosesc un rezultat intermediar | 1.124 | 1.016 | 1.037 | 1.119 |
| Cereri WebMeet rezolvate pe scene reconstruite | 125 | 119 | 124 | 121 |
| Alegerea categoriei sociale | 2.030 | 1.265 (62,3%) | 1.323 (65,2%) | 1.567 (77,2%) |
| Cereri rezolvate în subsetul SODA | 1.572 | 879 | 937 | 1.149 |
| Modificări nesolicitate, mai puține e mai bine | 3.459 | 0 | 3 | 0 |
| Refuzuri fără răspuns semantic | 8.137 | 164 | 136 | 5 |

În test, 5.997 de cereri vin din modulul de generare. Numai 514 sesiuni conțin două cereri și niciuna nu este mai lungă. Cele 22 de probe de reamintire după salvare au trecut la toate trei. Concluziile despre memoria de durată și fluența dialogului rămân deschise. [Cele 30 de replici SODA](blind.md) au fost selectate prin hash, cu ordinea modelelor amestecată la fiecare exemplu. Nu au fost încă evaluate de o persoană.

Pe testul comun, toolLLM obține cu 5,15 puncte procentuale mai mult decât wireVSS. Intervalul de încredere de 95% este între +4,57 și +5,75 puncte. Am folosit 10.000 de reeșantionări pereche pe sesiuni întregi. Intervalele sunt condiționate de modelele antrenate o singură dată.

## Dialoguri de desen cu alte formulări

În acest [test separat](../diagram_dialogue/wording_test.py) clientul oferă informația lipsă numai după clarificarea relevantă. O tablă corectă la final poate ascunde o greșeală intermediară.

| Măsură | Din câte | toolVSS | wireVSS | toolLLM |
|---|---:|---:|---:|---:|
| Toți pașii corecți | 128 | 74 (57,8%) | 83 (64,8%) | 89 (69,5%) |
| Doar starea finală a tablei | 128 | 77 | 85 | 97 |
| Clarificare potrivită | 48 | 24 | 24 | 32 |
| Modificări nesolicitate | 32 | 5 | 7 | 4 |
| Toți pașii corecți în grupul cu verbe rezervate | 32 | 31 | 30 | 24 |

La reușita tuturor pașilor, diferența toolLLM față de wireVSS este de +4,69 puncte, cu interval de 95% între −3,91 și +13,28. Cele 128 de dialoguri permit și inversarea clasamentului. În grupul cu verbe rezervate, precum „append” și „tint”, cele două modele pe fire au reușit mai des.

## Cum au învățat

[Datele](dataset.json) au 247.087 de cereri de antrenare în 190.109 sesiuni, 194.773 de formulări normalizate distincte și 329.878 de apeluri. Am ales epoca după pierderea pe 7.831 de cereri de dezvoltare. Am folosit aceleași exemple și un singur executor. Bugetul de calcul, mărimea și pregătirea anterioară diferă.

| Model | Intrare și decizie | Epoci, cea păstrată | Timp măsurat cu validare | Greutăți pentru browser |
|---|---|---|---:|---:|
| [toolVSS](toolVSS-fit.json) | Fire și stare agregată, câte un apel | 6, epoca 6 | 201,4 s | 2,14 MB |
| [wireVSS](wireVSS-fit.json) | Transformer pe fire, câte un apel | 6, epoca 5 | 375,5 s | 4,02 MB |
| [toolLLM](gemma-fit.json) | Text, schimburi anterioare și tablă, tot programul SOP | 2, epoca 2 | 5.665,8 s | 183,67 MB |

Am ajustat 100.326.016 parametri din straturile Transformer ale FunctionGemma 270M în 7.722 de actualizări. Matricea comună pentru intrare și ieșire a rămas fixă. Modelul anticipează identificatorii creați de apelurile anterioare din același program. Cele două modele pe fire primesc rezultatul real înainte de următoarea alegere. Toate apelurile trec prin executor. Textul răspunsului provine din unelte.

[Comenzile de pregătire și antrenare](README.md) și [distribuția toolLLM](../../models/editor/toolLLM/README.md) descriu resursele necesare. Pentru scorurile de test am folosit comportamentul editorului anterior extinderii gesturilor și citirile stocate în setul comun. Comanda de analiză citește predicțiile brute din stocarea externă.

```sh
source experiments/diagram_dialogue/env.sh
for mode in toolVSS wireVSS toolLLM
do
    python experiments/editor/compare.py "$mode" test
done
python experiments/editor/report.py
```

## Browser

Scorurile de mai sus folosesc greutățile de pe server înainte de cuantizare. Am verificat [exportul toolLLM Q5_0](compression-report.json) în Chromium pe prima cerere din 128 de sesiuni de dezvoltare alese prin hash. Toate cele 128 de programe SOP au coincis cu cele produse de modelul BF16. Ambele au reușit în 123 de cazuri. Timpul median de generare a fost 1,24 s, iar percentila 95 a fost 2,53 s pe un singur fir de execuție, fără încărcare și cititor. Aceste 128 de cazuri sunt distincte de dialogurile de test. Cele patru ZIP-uri se descarcă doar la alegerea toolLLM, împreună cu circa 10 MB de runtime. Cititorul se descarcă separat.

```sh
python experiments/editor/compression.py prepare
(cd ../nlu-demo && node tests/compression.mjs http://127.0.0.1:8789/)
python experiments/editor/compression.py measure
python experiments/editor/parity.py
node experiments/editor/parity.mjs
```

Pe cele 200 de cereri de control, Python și JavaScript au coincis la reexecuție și pentru fiecare dintre cele două modele pe fire, inclusiv cele 5 și respectiv 3 refuzuri. Proba acoperă toate cele 43 de operații selectabile și include exemple de antrenare când lipsește o operație.

## Ce a reparat patch-ul rVSS

Am verificat separat [gesturile din editor](https://github.com/ml-circuits-research/nlu-demo/blob/2978b7d/tests/gesture-language.mjs). Aceeași mișcare este descrisă prin coordonate și prin distanțe. Fiecare probă începe cu tabla inițială. Modelul primește numai textul cererii și contextul public obișnuit. Rezultatul Direct servește exclusiv la verificare. Cerem același SVG, aceeași selecție și nicio întrebare rămasă. [Fișierul cu toate propunerile](gesture-language.csv) conține trei etape de diagnostic. Sunt aceleași exemple repetate la fiecare etapă.

| Test în Chromium | toolVSS | wireVSS | toolLLM |
|---|---:|---:|---:|
| Coordonate absolute, inițial | 5/8 | 5/8 | 5/8 |
| După [păstrarea semnului de către cititor](https://github.com/ml-circuits-research/soplang-nlu/commit/2632f3f) | 7/8 | 8/8 | 5/8 |
| După [clasificarea numerelor cu semn în ambele modele pe fire](https://github.com/ml-circuits-research/sop-wireVM/commit/dae96221) | 8/8 | 8/8 | 5/8 |
| Aceleași mutări exprimate prin distanțe, versiunea finală | 0/8 | 0/8 | 0/8 |
| Redimensionări cu poziția și dimensiunile finale explicite | 0/4 | 0/4 | 0/4 |
| Aceleași redimensionări exprimate relativ | 0/4 | 0/4 | 0/4 |

La „Move API to x 334 and y -20.”, rVSS furnizează acum valoarea separată `-20`. Ambele modele pe fire o folosesc corect. toolLLM cere încă valoarea pozitivă `20`, iar executorul refuză referința lipsă. Patch-ul păstrează greutățile celor trei modele și ale cititorului.

La „Move Client 42 pixels down.” toate trei aleg direcția potrivită, dar operația draw-move merge un pas de grilă, aici 320 de pixeli. draw-at primește poziții absolute. Pentru distanțe relative trebuie extins contractul și apoi create exemple comune cu mutări, redimensionări și puncte de legătură. Formele noi, curburile și punctele de ancorare au devenit disponibile în Direct după antrenare.

```sh
cd ../nlu-demo
node tests/gesture-language.mjs http://127.0.0.1:8789/
```

Comenzile de browser presupun serverul static al demo-ului și Chromium. [Instrucțiuni pentru demo](https://github.com/ml-circuits-research/nlu-demo/blob/2978b7d/README.md).

## Verificare pe GitHub Pages

Am repetat proba de gesturi pe [versiunea publicată](https://github.com/ml-circuits-research/nlu-demo/commit/2978b7d). Citirile, apelurile propuse, răspunsurile și indicatorii de modificare și reușită coincid cu rezultatul local pentru cele 72 de încercări finale. Cele trei modele au mărit și colorat API, au adăugat steaua Spark și au mutat Cache sub API. Toate au salvat numele Mia. La întrebarea următoare, wireVSS și toolLLM l-au spus corect. toolVSS a ales o replică despre sine. Reușita din cele 22 de probe de memorie nu s-a păstrat în această sesiune mai lungă.

```sh
root=https://ml-circuits-research.github.io/nlu-demo/
node tests/editor-browser.mjs "$root" toolVSS wireVSS toolLLM
node tests/geometry-browser.mjs "$root" toolVSS
node tests/gesture-language.mjs "$root"
```
