# E54 · 20 de ratări din etapa 5

Am ordonat mesajele după numărul de ratări pentru aceeași formulare normalizată, apoi alfabetic. Am păstrat un singur exemplu pe conversație. [CSV-ul](stage5-misses.csv) conține răspunsurile integrale, numărul de apariții, modulul, conversația și poziția.

Coloana „Dovadă” arată propoziția din replica SODA care s-a potrivit literal cu o urmare asociată unei singure relații în datele de construcție. O etichetă unică poate fi greșită în context. De exemplu, „Same.” a primit eticheta de reacție, iar „Correct.” pe cea de atribut. „—” înseamnă că tabelul nu a prezis nicio relație. Aici nu s-au generat replici ale botului.

| Nr. | Mesaj SODA | Dovadă din răspunsul SODA | Predicție | Etichetă automată |
|---:|---|---|---|---|
| 1 | What is it? | A new car. | xReact | xWant |
| 2 | I don't know. I just feel like something is missing. | Missing? | xReact | xAttr |
| 3 | I want to be a writer. | A writer? | xReact | xAttr |
| 4 | Just chillin'. You? | Same. | — | xReact |
| 5 | Just studying for my upcoming biology test. You? | Same. | — | xReact |
| 6 | Not much, just chillin'. You? | Same. | — | xReact |
| 7 | Not much. Just hanging out. You? | Same. | — | xReact |
| 8 | Please? Just for me? | Fine. | — | xReact |
| 9 | Why? What did you do? | Nothing! | xAttr | xReact |
| 10 | Why? What's in it for you? | Nothing. | — | xReact |
| 11 | "You don't have to apologize, Xzavion. I understand why you did it." | A coward. | xReact | xAttr |
| 12 | (forced smile) | Cheers? | xReact | xEffect |
| 13 | (Lifting) Whoa, this is really heavy! Are you sure we can carry this? | Ready? | xAttr | xReact |
| 14 | ...and that equals 1 too! | Correct! | — | xAttr |
| 15 | A river. | Correct. | — | xAttr |
| 16 | About us. And I was wondering if you wanted to get married. | Married? | xAttr | xReact |
| 17 | Absolutely! I'm very flexible and adaptable. I don't mind changes at all, in fact, I actually thrive in environments where things are constantly changing because it keeps me on my toes and prevents me from getting bored. | Wonderful! | — | xReact |
| 18 | Absolutely. Cheers to that! | Cheers! | — | xEffect |
| 19 | Absolutely. In fact, I think you should consider becoming a mechanic. | Me? A mechanic? | xReact | xAttr |
| 20 | Absolutely. It's got a great taste and the bubbles are perfect. | Cheers! | xReact | xEffect |

## De unde provin cele 46 de cazuri diferență

Tabelul a avut dreptate singur în 154 de cazuri. Comparația constantă a avut dreptate singură în 200. Dintre acestea, în 146 tabelul nu a dat nicio relație, iar în 54 a dat o altă relație. Conform protocolului toate cazurile lipsă contează ca ratări.
