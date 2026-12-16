# De la informația primită la următoarea acțiune

16 decembrie. Obiectivul proprietarului este ca asistentul să identifice scopul, să folosească eficient instrumentele, să poată explica pașii și să susțină o conversație firească. Acest test acoperă cereri de informare și clarificări. Excludem tranzacțiile.

## Ce trebuie demonstrat

Folosim solicitări originale SGD. Înaintea ultimei informații necesare, asistentul trebuie să întrebe ce lipsește. După ce o primește trebuie să facă o consultare compatibilă. Dacă tot mai lipsește ceva, continuă să întrebe precis. În dialogurile autonome primește numai răspunsuri la întrebările proprii. Numărăm separat fiecare câmp cerut deși era cunoscut, inclusiv într-o întrebare mixtă, și fiecare apel greșit. Se raportează și eșecurile de interpretare ale simulatorului.

Rezultatul principal este cererea rezolvată fără câmp recerut, fără întrebări despre altceva și cu informația livrată dintr-un rând verificat. Arătăm separat rezolvările totale, apelurile efectiv greșite, blocările, rata de oprire, întrebările și fiecare serviciu. Cerem în plus ca progresul să nu provină din lansarea de apeluri pe conversație socială. Comparații pereche, 95% prin reeșantionarea dialogurilor în interiorul serviciilor. Raportăm și media pe servicii. Un câștig însoțit de mai multe erori rămâne rezultat de cercetare.

## Control

Politica actuală și o regulă care cere numai argumentele obligatorii lipsă. Aceleași texte inițiale, cititor, contracte, rezultate și buget de patru întrebări și un apel de citire. Nicio copie a răspunsurilor din istoric pentru asistent. Verificarea pe prefixe înregistrate rămâne separată de rezultatul autonom. Analizăm controlul de timp pe perechi în care după încă o replică tot lipsește un argument.

Învață numai din SGD train, pe variante ale căror efecte se pot verifica prin execuție locală, plus dialoguri sociale de antrenare drept controale negative. Un răspuns corect nu depinde de identitatea textului sau de copierea tuturor argumentelor istorice. Folosim development pentru selecție și înghețăm politica înainte de scorul pe test. Principale sunt serviciile absente din train cu deschideri noi și altele decât Flights_4. Raportăm separat serviciile absente și din development. Refolosirea arhivei inspectate anterior limitează concluziile. Fără răspunsuri ale unui LLM la antrenare.

## Cum verificăm dacă dialogul pare nefiresc

Qwen4 local vede doar schimburile vizibile, în ordine oarbă, apoi în ordine inversă. Cerem prima replică problematică și natura problemei. Nu dă verdictul despre rezultatul serviciului și nu generează semnal de antrenare. Începem cu 32 de scopuri din pilot, câte opt pentru fiecare condiție, toolVSS comparat cu reconfirmarea fiecărui câmp. În comparația nouă includem până la 64 de dialoguri de test alese prin hash înainte de a ști cine reușește, cu o limită pe serviciu. Inversările de preferință sunt neconcludente. Publicăm conversații complete și acordul cu repetițiile măsurabile.

## Înainte de prima ajustare a modelului

Antrenăm un scor comun pentru o întrebare despre o singură informație sau un apel complet. Alegem la dezvoltare pragul cu cele mai multe rezolvări fără întrebări inutile dintre cele cu cel mult numărul de apeluri greșite al politicii vechi, apoi cele mai puține erori și pragul mai mare. Praguri candidate 0,50, 0,70, 0,85, 0,90, 0,95, 0,98, 0,99 și 0,995. Aplicăm același prag în toate serviciile. Raportăm și varianta la 0,50. Fără ajustări pe test. Apelurile greșite includ cereri premature sau nejustificate care au întors zero rezultate. Separăm rata informațiilor greșite care ar fi ajuns la client.

La rulare folosim răspunsul original pentru aceeași întrebare completă. În lipsa lui, programul comunică numai valorile cerute, ca răspuns scurt. Raportăm cazurile care au necesitat această construcție. Furnizăm tuturor asistenților aceeași prezentare de rezultat, cu sursă. Pentru compararea pe prefixele istorice, decizia este apreciată pe informația disponibilă în acel moment. O pereche trebuie să își schimbe acțiunea dacă a primit ultimul câmp necesar. În controlul de timp mai lipsește cel puțin o valoare și a doua oară.

## Corecție după prima rulare

Agentul de review a identificat solduri amestecate între sesiuni în mediul de dezvoltare. [Prima versiune](initial/results.json) rămâne în istoric pentru audit. Începând de aici, filtrăm fiecare rezultat la sesiunea apelantului înainte de a-l putea afișa, atât la instruire cât și la evaluare. Facem verificarea și pentru ofertele publice. Cerem ca fiecare constrângere explicită diferită de valorile implicite să fie prezentă în apel. Un rezultat compatibil din întâmplare nu mai este creditat. Astfel un tabel incomplet nu poate ascunde o preferință omisă. Măsurăm dacă se schimbă concluzia și păstrăm separat numărul de apeluri greșite chiar când izolarea nu le poate furniza un rezultat.

Versiunea inițială a pus 617 întrebări de serviciu la 5.000 de deschideri SODA, față de 95 anterior. Aplicăm separat, la prima replică, filtrul existent de apartenență la o sarcină, ponderi neschimbate și pragul publicat de 0,5. Analiza este ulterioară inspecției testului. Raportăm și politica fără acest filtru. Refolosim aceeași listă de praguri de dezvoltare și aceeași regulă de alegere, fără a căuta un prag pe test. Separăm cererile complete, clarificările individuale și cele cu întrebări compuse după arhiva originală.

## Întrebare pentru transfer, după verificarea primelor rezultate

La prima abatere din cele 1.205 cereri incomplete ale testului, în 558 politica învățată s-a oprit deși exista o întrebare utilă. Pe dezvoltare exista aceeași problemă. Testăm ipoteza că, atunci când alege următorul pas, modelul pierde prea mult din legătura dintre cerere și contractul public. Modelul vechi primește deja un rang și o încredere calculate folosind această legătură.

Adăugăm doar dovezile publice deja calculate în Catalog, în formă comparabilă între servicii. Folosim toate intervențiile clientului de până acum. Păstrăm candidații, etichetele, numărul de actualizări și regula de decizie. Într-un control negativ aplicăm alte descrieri numai la această intrare nouă, fără a atinge candidații sau contractele de execuție. Permutăm între operații cu același număr de argumente obligatorii unde există cel puțin două, după o ordine stabilă. În control păstrăm aceleași ponderi.

Comparăm întâi la dezvoltare, la același prag de 0,50, față de varianta fără filtrul de conversație socială. Pentru a justifica trecerea pe test cerem mai multe rezolvări curate pe serviciile noi cu deschideri noi decât în ambele controale, fără depășirea bugetului inițial de apeluri greșite pe dezvoltare. Altfel oprim această variantă. Dacă trece, raportăm testul cu pragul fix, inclusiv activările sociale cu filtrul existent. Testul a fost deja inspectat. Nu îl considerăm o confirmare independentă. Rămân relevante și erorile prezentate utilizatorului și rezultatele pe toate serviciile.
