# Dialog printr-un model al situației

Vrem ca asistentul să urmărească despre cine și despre ce vorbim, să rețină schimbări, să ceară date lipsă și să continue o activitate după o întrerupere. Alegerile se învață. Efectele sunt verificabile. Limita este lumea descrisă în sesiune, inclusiv desenul curent. Asistentul nu are o biografie sau acces la fapte externe prin simpla memorare a conversației.

## De ce aceste priorități

[Inventarul reproductibil](inventory.json) folosește numai rândurile train din modulele SODA 0–119. Din 13.864.817 propoziții analizate, 6.795.269 conțin mai multe clauze, 8.198.008 o relație sintactică, 1.674.374 un posesiv și 1.790.098 o clauză interogativă. În construcțiile posesive apar frecvent familia, prietenii, munca, timpul și viața de zi cu zi. Posesivul poate marca o legătură socială, un rol sau o proprietate. „My day” și „my manager” cer interpretări diferite.

În [anotările existente](https://github.com/ml-circuits-research/webmeet-dataset/tree/main/corpus-annotations) am numărat separat 649.570 de rânduri marcate train. 366.014 au roluri și 52.987 au referințe. Sunt 32.125 cu eticheta corecție. Un rând poate avea mai multe etichete. Aceste corpusuri au multe sarcini de servicii. Frecvențele lor nu descriu proporția întrebărilor în conversația obișnuită. Nici prezența unei relații sintactice în SODA nu dovedește că am identificat o relație semantică.

```sh
bash experiments/editor/paraphrases/submit.sh dialogue-inventory-sources experiments/editor/dialogue/inventory.py
```

SODA este o colecție de dialoguri sintetice (Kim et al., CC BY 4.0). Folosim circuitele spaCy deja calculate din [sop-llm-dataset](https://github.com/ml-circuits-research/sop-llm-dataset). Păstrăm separat fiecare sursă de adnotări și condițiile din ATTRIBUTION.md. Publicăm aici doar agregate.

## Ontologia de lucru

Aliniem termenii la [semantic-goal](https://github.com/ml-circuits-research/soplang-nlu/blob/main/schemas/semantic-goal/schema.sop) pentru a putea folosi ulterior cititori diferiți. Intrarea VSS rămâne sintaxa. Etichetele de antrenare și interpretările de referință rămân ascunse la inferență.

| Nivel | Ce trebuie distins | Exemplu de generalizare |
|---|---|---|
| Participanți și entități | vorbitor, destinatar, persoane și grupuri, locuri, obiecte, organizații, activități, concepte, obiecte ale editorului | două persoane cu același nume, o persoană și un nod cu aceeași etichetă |
| Relații și atribute | identitate, tip, proprietate, apartenență, rol social, parte din întreg, localizare, preferință, stare | aceeași operație găsește orașul unui coleg sau culoarea unui obiect |
| Evenimente | ce s-a întâmplat, cine, asupra cui, cu cine, unde, când, scop, cauză, rezultat | mutare, lucru, întâlnire, învățare, schimbare de stare |
| Punct de vedere | cine afirmă, în ce replică, despre ce moment, negație, incertitudine, intenție, corecție, citat | intenția cuiva de a pleca nu înseamnă că a plecat |
| Discurs | subiect curent, fire deschise, întrebare în așteptare, întrerupere, acord, revenire, cerere de acțiune | „da” depinde de întrebare, iar selecția din editor supraviețuiește unei discuții |
| Scop și răspuns | informație cerută, verificare, explicație, comparație, decizie, clarificare, reacție socială | răspuns la mai multe întrebări folosind rezultate anterioare |

O entitate are identitate stabilă în sesiune. Numele, relația cu altcineva și expresia prin care a fost menționată sunt lucruri distincte. O afirmație este o legătură cu sursă și stare. O corecție o înlocuiește în vederea curentă păstrând istoricul. Pentru valori multiple se cer constrângeri suplimentare. O întrebare lasă o poziție deschisă. Un eveniment grupează mai multe roluri pe aceeași identitate. Cunoștințele lexicale și așteptările probabile pot propune tipuri sau interpretări. Ele nu devin automat fapte din sesiune.

## Ce învață modelul

1. **Identificarea** alege ce mențiuni desemnează vorbitorul, interlocutorul, o entitate cunoscută, un rol relativ sau o referință încă ambiguă. Un tool poate propune tipuri din taxonomii. Omonimia rămâne vizibilă.
2. **Interpretarea** alege tipul relației și leagă participanții. Același mecanism lucrează cu entități și evenimente. Un câmp nou în ontologie folosește aceleași operații dacă nu schimbă semantica acțiunii.
3. **Actualizarea** deosebește observația, completarea, conflictul, corecția și retragerea. Scrierea păstrează proveniența. Nu memorăm o întrebare, o simplă presupunere sau o replică a asistentului drept afirmație a utilizatorului.
4. **Consultarea** caută în ambele direcții, leagă două relații, compară valori, caută cauza sau scopul explicit. Cazurile fără sprijin rămân necunoscute. La ambiguitate se cere detaliul care desparte candidații.
5. **Conversația** alege între răspuns, confirmare, întrebare, continuarea unei sarcini și reacție socială. Formularea primește rezultatul verificat și perspectiva participanților. Păstrăm numărul întrebărilor repetitive, schimbările de subiect și reacțiile nepotrivite ca măsuri separate de corectitudinea datelor.

## Ordine de lucru și verificare

| Etapă | Ce livrăm | Ce verificăm independent |
|---|---|---|
| Stare și operații | scheme de tooluri, stare cu sursă, identificare, afirmații, corecții, căutare, răspuns și întrebare, integrare în sesiunea editorului | execuție impusă pe relații diferite, inversare de roluri, valori vechi, necunoscute, lipsa modificărilor pe tablă |
| Date comune | scenarii compuse prin operații pe un model de referință separat, texte și sintaxă reale, apeluri executate pe starea publică | amprente, gruparea sesiunilor și reformulărilor, audit de suprapunere, separarea erorilor de citire, operație și atribuire |
| Antrenare mixtă | aceleași cereri pentru toolVSS, wireVSS și toolLLM. Păstrăm formele de desen, conversațiile sociale și cazurile de alternanță. Reexprimăm apelurile vechi de memorie prin operațiile noi | rezultate pe propriul istoric, regresii de desen, întrebări răspunse, actualizări corecte, invenții, modificări nesolicitate și revenirea la activitate |
| Evenimente și explicații | roluri temporale și cauzale, opinii, intenții și fapte relatate, mai multe subiecte | schimbăm o singură relație, rolul sau momentul. Se schimbă numai concluziile care depind de aceasta. Motivul necunoscut nu se inventează |
| Conversație deschisă în limitele acoperirii | reacții și clarificări bazate pe situație, formulări variate | conversații noi citite în orb, inclusiv eșecuri. Validarea automată a faptelor singură nu măsoară naturalețea |

Pentru date folosim relațiile și coreferințele adnotate numai acolo unde pot fi urmărite până la text. Din dialogurile SODA extragem structuri, limbaj și candidați de tranziție. Un plan folosit ca țintă trece prin executor. Replica viitoare poate fi indiciu la pregătirea datelor. Modelul vede la decizie doar istoricul realizat, cererea și rezultatele disponibile. Păstrăm formulările valide semantic chiar când cititorul eșuează și le raportăm separat de exemplele executabile.

Cele 240 de dialoguri de diagnostic deja inspectate rămân o regresie. Testul nou separă familii de formulări, valori, combinații de relații, distrageri și lungimi. Măsurăm și întrebarea finală după un eșec anterior, ca să distingem pierderea subiectului de o singură comandă ratată. Comparăm și cu apelurile corecte impuse. Dacă acestea eșuează problema este în reprezentare, citire sau execuție. Dacă trec, măsurăm prima alegere și legarea argumentelor. Nu extindem ontologia cu un tip nou doar pentru a rezolva o replică observată.
