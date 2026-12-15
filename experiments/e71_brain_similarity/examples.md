# E71 · Twenty A/B disagreements

The sample uses SHA-256 of test name, vertical bar and case ID. It takes up to four outcome disagreements per test, then fills by global digest order. The missing-source control had zero disagreements. This selection illustrates differences and cannot estimate their frequency.

A uses exact owner and field in memory, sparse E60 retrieval for intents, the original E54 table lookup for events and a word frequency cosine on E45. B uses the bound word star. Memory answers are independent branches. Each event shows one test tail and whether it is among five predicted tails.

| Test and ID | Input | Expected | A | B |
|---|---|---|---|---|
| event 40547e2a00d792073c3e | personx watches persony perform | curious | in top five | miss via no reading |
| event e39bd2cee9827aac012c | personx works on the newspaper | responsible | miss | in top five via personx works on the wall |
| event b2f009a48ec9a9c81448 | personx gains support | loyal | miss | in top five via personx receives support |
| event d12545c25afaee93fa0d | personx and persony going together | excited | miss | in top five via personx and persony arguing |
| event 9a956e0156aa32ba90b7 | personx moves to new house | excited | miss | in top five via personx moves to hug persony |
| event 30e756d93aee2739ab09 | personx kicks down door | aggressive | miss | in top five via personx kicks a footy |
| intent 648 | what subjects or areas are you familiar with | self-abilities | self-abilities | other |
| intent 3621 | what name do you go by, ai | self-name | self-name | self-identity |
| intent 3625 | what name do you want me to use | self-name | self-name | other |
| intent 890 | which company were you designed by | other | other | self-age |
| memory 19-0-0-3-0 | My chauffeur is Ryan. Your teacher is Helen. Your chauffeur is Anna. My teacher is Mark. Which person is my chauffeur? / Which person is your chauffeur? | Ryan / Anna | Ryan. / Anna. | I see. / I'm not sure. |
| memory 5-1-0-3-0 | My brother is Rose. Your pilot is Thomas. Your brother is James. My pilot is Sofia. Which person is my pilot? / Which person is your pilot? | Sofia / Thomas | Sofia. / Thomas. | I see. / I'm not sure. |
| memory 13-0-0-3-0 | My daughter is Thomas. Your attendant is Rose. Your daughter is Sofia. My attendant is James. Which person is my daughter? / Which person is your daughter? | Thomas / Sofia | Thomas. / Sofia. | I see. / I'm not sure. |
| memory 5-0-0-1-0 | My pilot is Thomas. Your brother is Rose. Your pilot is Sofia. My brother is James. Do you recall my pilot? / Do you recall your pilot? | Thomas / Sofia | Thomas. / Sofia. | I do not have feelings. / I'm not sure. |
| trap 271-negated | Diana admires Rocky. / Diana does not admire Rocky. | different | same (0.516) | different (0.235) |
| trap 953-reversed | Oscar admires Spot. / Spot admires Oscar. | different | same (1.000) | different (0.023) |
| trap 53-reversed | Emma helps Luna. / Luna helps Emma. | different | same (1.000) | different (0.268) |
| trap 8-reversed | John helps Toby. / Toby helps John. | different | same (1.000) | different (0.290) |
| trap 388-negated | Sam admires Luna. / Sam does not admire Luna. | different | same (0.516) | different (0.195) |
| trap 613-negated | Sam owns Rocky. / Sam does not own Rocky. | different | same (0.516) | different (0.213) |
