# toolVSS · Cum verificăm dacă învață să conducă discuția

**Propunere pentru review, 16 decembrie. Decizia cerută este dacă merită să construim întâi mediul care permite verificarea mai multor drumuri. Antrenarea pe efectele acțiunilor este oprită.**

Vrem ca toolVSS să înțeleagă ce încearcă să obțină omul, să ceară informațiile lipsă și să folosească rezultatele instrumentelor până când cererea e rezolvată. Pot exista mai multe drumuri bune.

## De ce nu știm încă dacă merge

Să presupunem că pentru o operație trebuie aflate A, B și C. În înregistrare cineva a întrebat întâi despre A și B, apoi despre C. toolVSS întreabă despre A și C. Avem o replică despre A și B și o replică despre C. Dacă îi dăm ambele, îi dezvăluim și B, deși nu l-a cerut. Dacă închidem dialogul, nu aflăm dacă ar fi cerut apoi B.

Am găsit problema pe date. Din 299 de dialoguri de test care cer cel puțin două schimburi după regulile simulatorului, în **137 (45,8%)** prima întrebare conține exclusiv câmpuri cerute și în dialogul original, dar nu putem livra o replică întreagă potrivită. În **61 (20,4%)** toolVSS alege alt serviciu. Opt trasee ajung demonstrabil la primul apel corect. Celelalte nu pot fi declarate toate greșite. [Măsurători și limite](experiments/question_budget/README.md)

## Ipoteza

Dacă din aceeași poziție încercăm mai multe mișcări și vedem care permit atingerea scopului, un model mic poate învăța să aleagă mai bine decât dacă imită următoarea întrebare. Ipoteza poate fi falsă. Mai întâi trebuie să demonstrăm că putem observa efectul alegerii.

## Proba pe care o propun

1. **Construim un mediu verificabil.** Din contracte, dialoguri și rezultatele apelurilor reconstruim ce informații poate furniza interlocutorul. Începem cu operații de consultare. Păstrăm separat scopul privat al evaluatorului și ce a văzut toolVSS. În simulare, putem răspunde numai despre A și C dacă avem surse independente, verificabile pentru fiecare. Separăm aceste răspunsuri reconstruite de replicile originale. Orice continuare fără suport rămâne necunoscută.
2. **Verificăm că proba cere navigare.** Din aceeași stare publică, schimbăm ce informații află programul. Într-o ramură află A și C, în alta B și C. Pentru a continua trebuie să folosească ce a aflat. Includem și ramuri cu aceeași ultimă observație și istorii diferite. Dacă o secvență fixă sau o politică ce vede doar ultima replică poate rezolva la fel de bine sarcina, proba nu demonstrează folosirea istoricului.
3. **Învățăm din consecințe.** Doar pe datele de antrenare, încercăm mai multe acțiuni permise din aceeași stare. Lăsăm aceeași politică să continue singură. Comparăm acțiunile cu rezultat verificat. O rută neobservabilă nu devine exemplu negativ. Fără note umane sau de la LLM. Intrarea și ieșirea rămân circuite SOP Lang, iar tool-urile fac operațiile.
4. **Testăm transferul.** Înghețăm înainte de antrenare probleme noi, cu servicii, valori și combinații de pași ținute deoparte. Comparăm imitația și învățarea din consecințe cu același model, aceleași informații și același buget. Niciun răspuns viitor, câmp lipsă sau pas corect nu este oferit de evaluator la rulare.

## Ce ar conta ca progres

Măsura principală este **procentul cererilor rezolvate integral pe probleme noi**, indiferent de traseu. Verificăm rezultatul și respectarea constrângerilor, inclusiv valorile care contează pentru utilizator. Raportăm separat erorile, opririle, continuările necunoscute, întrebările redundante și numărul de apeluri. Un câștig provenit numai din schimbarea evaluatorului nu intră în bilanțul modelului.

Dacă mediul nu poate produce suficiente alternative verificabile sau răspunsurile divulgă soluția, oprim înainte de antrenare. Dacă avantajul dispare pe probleme noi, nu avem dovadă de generalizare. Chiar și un succes aici cere o verificare separată a conversației naturale.

## Întrebări pentru reviewer

- Cum putem verifica independența informațiilor A, B și C fără a inventa răspunsurile omului?
- Poate o strategie fără memorie să treacă proba propusă? Ce scurtătură ne scapă?
- Cum verificăm echivalența a două rezultate când apelurile sau argumentele opționale diferă?
- Ce rezultat ar justifica investiția într-o antrenare mare și ce rezultat ar invalida ipoteza?

Acesta este singurul plan curent. Reviewerul poate lăsa observațiile în [review-feedback.md](review-feedback.md). Așteptăm decizia proprietarului înainte de a continua.
