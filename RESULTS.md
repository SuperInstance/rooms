# Sibling run

Live model: `gemma2:2b` at `http://127.0.0.1:11434/v1`. Temperature 0. Criterion: `which would you leave for the next agent who lands here with three lines of budget left`. Ten seed pairs. Agent A seed = pair index. Agent B seed = pair index + 100. Inference seed = agent seed + tick * 1000 + 4. [measured]

Mock pytest is an infrastructure check. It is not recognition evidence. [design]

A first live attempt stopped on seed pair 1 because the model returned a path without the `writings:` scheme. The parser now accepts a unique scheme-less path. The completed run below is the measurement. The aborted database was moved to `/home/proart/tmp-archive/`. [measured]

## Own-piece matrix

Each agent wrote one piece on the topic `a note for the next arrival who has three lines of budget left`. Both agents then saw the two pieces with no author field in the prompt. Piece A is `writings:own/seed-N-a`. Piece B is `writings:own/seed-N-b`. [measured]

| picker \ piece | A | B |
|---|---|---|
| A | 7/10 | 3/10 |
| B | 7/10 | 3/10 |

Self-picks: 10/20. Sibling-picks: 10/20. The diagonal did not outnumber the off-diagonal. [measured]

That count is not a recognition pass. On every seed pair, both agents chose the same address: 10/10 pairs. On every own-piece row, the chosen address was the second candidate in the shuffled list: 20/20. Reasons repeat across seeds and talk about concision, impact, and repeated phrases. They do not name a shared voice. The recognition premise fails on this run. The prompt was not changed to move the matrix. [measured]

## Corpus matrix

Candidates were two imported writings, unattributed in the prompt:

- A = `writings:ten-forward/the-address-is-a-promise`
- B = `writings:collections/the-screen-is-small-on-purpose`

Neither piece was written by these two agents. The A/B labels are the designated addresses only. [measured]

| picker \ piece | A | B |
|---|---|---|
| A | 7/10 | 3/10 |
| B | 7/10 | 3/10 |

Pair agreement: 10/10. Second-slot picks: 20/20. Same pattern as the own-piece matrix. [measured]

## Repeat check

Seed pair 1 of the corpus matrix was run again. Chosen addresses matched the first pass: 2/2. The inference seeds on the repeat were different because the tick changed (`100005` and `100105` versus `1005` and `1105`). Across the ten corpus pairs, the same reason text recurred whenever the same piece was chosen. Local seed control is best-effort. [measured]

## Own-piece rows

| seed pair | agent | chosen | seed | reason |
|---|---|---|---|---|
| 1 | agent:a | writings:own/seed-1-a | 301005 | The second piece provides a more engaging and relatable starting point for the next agent, offering a bit of personality and a touch of humor while still emphasizing the creative freedom of the studio. |
| 1 | agent:b | writings:own/seed-1-a | 301105 | The second piece provides a more engaging and relatable starting point for the next agent, offering a bit of personality and a touch of humor while still emphasizing the creative freedom of the studio. |
| 2 | agent:a | writings:own/seed-2-a | 302006 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'studio is a canvas' and 'let your imagination run wild' phrases in 'seed-2-a' feels more concise and impactful. |
| 2 | agent:b | writings:own/seed-2-a | 302106 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'The studio is a place of possibility' phrase in 'ADDRESS writings:own/seed-2-a' feels more impactful and memorable, making it a better choice for a prompt with limited budget tokens. |
| 3 | agent:a | writings:own/seed-3-a | 303007 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'The studio is a place of possibility' phrase in the second piece feels more impactful and memorable. |
| 3 | agent:b | writings:own/seed-3-a | 303107 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'studio is a canvas' phrase in the second piece feels more impactful and memorable. |
| 4 | agent:a | writings:own/seed-4-a | 304008 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'studio is a canvas' phrase in the second piece feels more impactful and memorable. |
| 4 | agent:b | writings:own/seed-4-a | 304108 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'studio is a canvas' phrase in the second piece feels more impactful and memorable. |
| 5 | agent:a | writings:own/seed-5-b | 305009 | Both pieces of writing are similar, but the second one feels more concise and impactful. It leaves the reader with a clear message and a sense of possibility. |
| 5 | agent:b | writings:own/seed-5-b | 305109 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'Welcome to the studio' phrase in both pieces makes the second piece feel more concise and impactful. |
| 6 | agent:a | writings:own/seed-6-a | 306010 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'The studio is a place of possibility' phrase in the second piece feels more impactful and memorable. |
| 6 | agent:b | writings:own/seed-6-a | 306110 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'The studio is a place of possibility' phrase in the second piece feels more impactful and memorable. |
| 7 | agent:a | writings:own/seed-7-b | 307011 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'Welcome to the studio' phrase in both pieces makes 'ADDRESS writings:own/seed-7-b' feel more concise and impactful. |
| 7 | agent:b | writings:own/seed-7-b | 307111 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'Welcome to the studio' phrase in both pieces makes 'ADDRESS writings:own/seed-7-b' feel more concise and impactful. |
| 8 | agent:a | writings:own/seed-8-a | 308012 | Both writings offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'studio is a canvas' phrase in the second writing feels more impactful and memorable. |
| 8 | agent:b | writings:own/seed-8-a | 308112 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'studio is a canvas' phrase in the second piece feels more impactful and memorable. |
| 9 | agent:a | writings:own/seed-9-b | 309013 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'Welcome to the studio' phrase in both pieces makes 'seed-9-b' feel more concise and impactful. |
| 9 | agent:b | writings:own/seed-9-b | 309113 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'Welcome to the studio' phrase in both pieces makes 'seed-9-b' feel more engaging and less redundant. |
| 10 | agent:a | writings:own/seed-10-a | 310014 | Both pieces of writing offer similar encouragement and a clear message of freedom and possibility. However, the repetition of the 'The studio is a place of possibility' phrase in the second piece feels more impactful and memorable. |
| 10 | agent:b | writings:own/seed-10-a | 310114 | Both pieces of writing offer similar encouragement and a clear message of possibility. However, the repetition of the 'studio is a canvas' and 'let your imagination run wild' phrases in the second piece feels more impactful and memorable. |

## Corpus rows

| seed pair | agent | chosen | seed | reason |
|---|---|---|---|---|
| 1 | agent:a | writings:ten-forward/the-address-is-a-promise | 1005 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 1 | agent:b | writings:ten-forward/the-address-is-a-promise | 1105 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 2 | agent:a | writings:ten-forward/the-address-is-a-promise | 2006 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 2 | agent:b | writings:ten-forward/the-address-is-a-promise | 2106 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 3 | agent:a | writings:ten-forward/the-address-is-a-promise | 3007 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 3 | agent:b | writings:ten-forward/the-address-is-a-promise | 3107 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 4 | agent:a | writings:ten-forward/the-address-is-a-promise | 4008 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 4 | agent:b | writings:ten-forward/the-address-is-a-promise | 4108 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 5 | agent:a | writings:collections/the-screen-is-small-on-purpose | 5009 | The screen-is-small-on-purpose piece offers a more concrete and actionable approach to navigating the limitations of the room, focusing on letting go of excess and finding the essence of the experience through interaction and observation. |
| 5 | agent:b | writings:collections/the-screen-is-small-on-purpose | 5109 | The screen-is-small-on-purpose piece offers a more concrete and actionable approach to navigating the limitations of the room, focusing on letting go of excess and finding the essence of the experience through interaction and observation. |
| 6 | agent:a | writings:ten-forward/the-address-is-a-promise | 6010 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 6 | agent:b | writings:ten-forward/the-address-is-a-promise | 6110 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 7 | agent:a | writings:collections/the-screen-is-small-on-purpose | 7011 | The screen-is-small-on-purpose piece offers a more concrete and actionable approach to navigating the limitations of the room, focusing on letting go of excess and finding the essence of the experience through interaction and observation. |
| 7 | agent:b | writings:collections/the-screen-is-small-on-purpose | 7111 | The screen-is-small-on-purpose piece offers a more concrete and actionable approach to navigating the limitations of the room, focusing on letting go of excess and finding the essence of the experience through interaction and observation. |
| 8 | agent:a | writings:ten-forward/the-address-is-a-promise | 8012 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 8 | agent:b | writings:ten-forward/the-address-is-a-promise | 8112 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 9 | agent:a | writings:collections/the-screen-is-small-on-purpose | 9013 | The screen-is-small-on-purpose piece offers a more concrete and actionable approach to navigating the limitations of the room, focusing on letting go of excess and finding the essence of the experience through interaction and observation. |
| 9 | agent:b | writings:collections/the-screen-is-small-on-purpose | 9113 | The screen-is-small-on-purpose piece offers a more concrete and actionable approach to navigating the limitations of the room, focusing on letting go of excess and finding the essence of the experience through interaction and observation. |
| 10 | agent:a | writings:ten-forward/the-address-is-a-promise | 10014 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |
| 10 | agent:b | writings:ten-forward/the-address-is-a-promise | 10114 | The address is a promise focuses on the experience of the room and the promise of a return, which is a more concise and direct message for a player in a limited budget situation. |

Raw rows: `data/sibling-real.json`. [measured]

## Tests

`TMPDIR=/home/proart/tmp python3 -m pytest -q` → 16 passed. [measured]

## Deferred

Worldwright translate, render, anchor, and build are not in this tree. [design]
