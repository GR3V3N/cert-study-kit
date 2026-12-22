# Writing a question bank

For when no bank was supplied. One bank per exam, `<CODE>-Question-Bank.txt`, with `<CODE> practice test` as its first line, feeds the interactive quiz, the question video and the practice round in the guide. Layout: `question-bank-format.md`.

## What goes in
- **Original questions only**, written from the reference material in your own scenarios. Never open, copy or paraphrase practice tests, dumps or question sites while writing. Search for documentation, not for questions.
- **Check every claim** in the scenario, the right answer and each wrong option against the reference material. If nothing authoritative supports a claim, change the claim. Prefer the version the exam is on, and that version's own wording.
- **Prefer the publisher's own documentation source** when it has one that can be read in bulk, such as a public documentation repository. It is faster and more reliable than page-by-page fetches.
- **Spread by blueprint weight.** Round so that every domain has at least two questions, and cover different objectives rather than one topic twice.
- **Exam style:** mostly short scenarios that ask for the best action. Include multi-answer questions only if the exam has them, about one in ten, ending in "(Choose two.)" with five options.
- **Neutral scenarios:** invented apps and departments, no real companies, no names of people.

## Wording
- Scenario: two or three short sentences, then the question. At most 260 characters.
- Options: 45 to 105 characters, one idea each, no final period. Keep them within about 1.3 times each other in length, with the same level of detail.
- Exactly one defensible answer (or the stated number). Each wrong option is tempting and wrong for a reason you can name. No trick wording, no "all of the above".
- **Do not make the answer predictable.** Spread the correct letter evenly, and make the correct option the longest in no more than about a quarter of the questions. Decide letter and length before writing, not after.
- Explanation: one sentence on why the answer is right and one on why the most tempting option is wrong. Do not refer to options by letter; the quiz shuffles them.

## Check it
`node scripts/build_test.mjs <bank>` prints the count, the domains and quality notes. For a bank you wrote, fix every note. Then read all questions once more against each other for overlap.
