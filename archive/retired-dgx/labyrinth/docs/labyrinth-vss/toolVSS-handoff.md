# Ce să testezi acum în toolVSS

**Sarcina imediată** este să compari modelul `combined` existent cu același model antrenat pe etichetele `echo`. Păstrează modelul activ, executorul și verificarea E66. Schimbă numai țintele de antrenare. Codul este în arhiva labyrinthVSS, în modulul `experiments.labyrinth_vss.train_toolvss_echo`.

## De ce merită acest test

Am verificat [sop-wireVM la fcdbc2e](https://github.com/ml-circuits-research/sop-wireVM/tree/fcdbc2e9fc9b554791969574ed46a63ffcb0f5a5/experiments/effects) și registrul de rezultate SGD dev. Din 1.007 cereri, 347 pierd deja setul corect de câmpuri, 38 au câmpurile corecte dar valori nerezolvate, 154 au valorile corecte fără livrare verificată și 468 ajung corect la utilizator. Aș interveni întâi asupra celor 347.

În auditul semnalului automat au lipsit 381 de câmpuri individuale. **224 sunt booleene.** Un răspuns precum „Pets are welcome” poate exprima valoarea `True` fără să conțină acel literal. Analiza folosește referințele după extragerea etichetelor, exclusiv pentru măsurare.

## Modificarea testată

Folosește reuniunea dintre `new_coordinates(...)` și `BooleanTeacher.propose(obs, reply)['echo']`. Metoda returnează deja reuniunea. Pentru fiecare câmp boolean încă nevizibil cere consens între rândurile compatibile. Extrage termeni distinctivi din numele și descrierea publică a câmpului. Cere ca întrebarea și răspunsul observat să aibă fiecare cel puțin un asemenea termen al aceluiași câmp. Termenii pot fi diferiți. Adaugi **identitatea câmpului**. Valoarea va veni numai din rezultatul verificat. Replica viitoare este permisă în construirea etichetelor offline și în auditul lor. Nu poate intra în predicția unei cereri evaluate.

| Etichete exacte | Referință actuală | Cu echo |
|---|---:|---:|
| Dev, toate cererile | 663/1.007 | 761/1.007 |
| Dev, câmpuri multiple | 200/412 | 264/412 |
| Test, toate cererile | 1.050/1.663 | 1.193/1.663 |
| Test, câmpuri multiple | 310/681 | 408/681 |
| Dev, activări false pe cereri goale ↓ | 227/2.890 | 230/2.890 |
| Test, activări false pe cereri goale ↓ | 375/4.866 | 380/4.866 |

Rezultatele sunt exploratorii, pe populații deja examinate. Măsoară etichetarea cu replica observată. Antrenarea comparativă completă și efectul asupra livrării rămân de verificat. Nu extinde automat fereastra cu încă o replică. Pe dev acest control a redus potrivirile multiple de la 200 la 185.

## Comenzile pentru sesiunea de lucru

Din rădăcina checkout-ului, cu arhiva extrasă lângă proiect, rulează într-un shell Bash. Varianta de mai jos adaugă fișierele experimentale fără să atingă punctul de intrare al chatului.

```bash
KIT="$(realpath ../labyrinthVSS)"
python "$KIT/install.py" --repo . --no-register --apply
source experiments/effects/env.sh
python -m unittest discover -s tests -p 'test_labyrinth*.py'
python -m unittest discover -s tests -p 'test_effects.py'
CUDA_VISIBLE_DEVICES=0 python -B -m experiments.labyrinth_vss.train_toolvss_echo \
  --out-dir ../external-data/wirevm/echo-01
```

Pe CPU omite `CUDA_VISIBLE_DEVICES=0`. Directorul rezultat trebuie să fie nou. Folosește mediul existent pentru `experiments/effects`, cu arhiva originală E37 la calea din `experiments/e37_planning/services.py`, versiunea rVSS cerută de `experiments/discourse/source.json`, bibliotecile și modelele din `spark/README.md`. Scriptul verifică amprenta semnalului original. Generează E66-e63 dacă lipsește. Nu publica fișierele rezultate. Codul de antrenare a fost verificat pe un lot mic, fără rularea integrală a celor două antrenări.

**Raportul cerut** trebuie să compare pe aceleași dialoguri `combined` și `echo`, cu inițializare identică, 12 epoci, 256 exemple pe lot, 2.328 actualizări pe variantă și același prag. Salvează ambele predicții înaintea accesării referințelor. Compară în primul rând `multiple.correct`, apoi `requests.correct`, `wrong`, `negative.spoken`, `values`, `uncertified` și intervalele pereche pe dialog. Verifică separat serviciile noi. Nu promova o creștere de acoperire care mărește erorile sau răspunsurile nesolicitate fără o analiză explicită a compromisului.

**A doua intervenție**, separată de antrenare, este `ResidualSession` din `wirevm/tools/labyrinth/effects_bridge.py`. Cere o clarificare numai dacă un câmp public separă rezultate incompatibile. Pe subsetul cu obiective identificate corect, politica cu maximum opt opțiuni poate recupera 19 din 38 de blocaje într-un pas, presupunând răspuns perfect și toate câmpurile auxiliare permise. Este un diagnostic înainte de randare. Testează-l separat de `echo`.

Nu importa politica socială SODA în `toolVSS`. Folosește documentul tehnic și rapoartele din `artifacts/` pentru reproducere.
