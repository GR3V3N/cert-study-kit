# Question bank format: full rules

The same file feeds the interactive quiz and the question video. For writing a new bank, see `question-writing.md`.

The parser lives in `assets/practice-test.html` (function `parseBank`). These are its rules.

## Title
The first non-empty line, cut to 90 characters. It also identifies the bank: attempt history is filed under it, and each question's record under the question's wording. Correcting one question therefore resets only that question.

## Weight table (optional)
Any line before the answer key with tab-separated columns, where column 2 is a percentage (`15%`), defines a domain and its blueprint weight. The header row and any other columns are ignored. With weights for every domain, tests are split by weight; otherwise by how many questions each domain has.

## Domain headings (optional)
A line becomes a domain heading when either:
- it exactly matches a domain name from the weight table, or
- it is short (60 characters or fewer), has no tab, does not end in `. ? : ; ,`, and the next non-empty line is a numbered question.

Questions before any heading go under "General".

## Questions
- Start with a number and `.` or `)` followed by a space: `12. Text` or `12) Text`.
- A line after the question and before its first option is joined to the question text (wrapped questions).
- Lines before the first question are intro text and ignored, apart from weight-table rows and a heading right before question 1.

## Options
- A letter A to H followed by `.` or `)` and a space: `A. Text` or `B) Text`.
- They must run in order (A, B, C…); out-of-order letters produce a warning.
- A non-option line after an option is joined to that option (wrapped options).
- Each question needs at least two options.

## Answer key
- Starts at the first line beginning `Answer key`, `Answers` or `Answer` (any case). In another language any short heading of its own works (`Svarnøgle`, `Lösungen`), as long as the first line after it is a key entry.
- Entries: `<number>. <letters> <separator> <explanation>`
  - letters: `B`, or several separated by commas, `&` or `and`: `A, C` / `A & C` / `A and C`
  - separator: em dash `—`, en dash `–`, hyphen `-` or colon `:`
  - explanation optional; following lines that are not a new entry or a domain name are joined to it
- Domain headings inside the key are ignored.

## Answers under each question (also accepted)
A line such as `Answer: B` or `Correct answer: A, C` directly after the options. An explanation can follow on the same line after a separator, or on the next lines (a leading `Explanation:` is dropped). End the explanation with a full stop, or a short last line may be read as a domain heading. If a key at the end also has an entry for the question, the key wins.

## Multi-answer questions
Any question whose key has more than one letter is a multi-answer question (checkboxes, exactly that many picks). If the question text says "Choose two/three/four" and the key disagrees, the parser warns.

## What gets skipped (with a warning shown on the page)
- a question with no key entry
- a key that names an option that doesn't exist
- a question with fewer than two options
- a second question with a number already used

## Converting other shapes (do this before inserting)
| Source shape | Convert to |
|---|---|
| `a)`, `(a)`, `A:` options | `A. ` |
| `Q7.` / `Question 7:` | `7. ` |
| key as a table (`7 | B | why`) | `7. B — why` |
| correct option marked with `*` or bold | remove the mark; add `n. <letter>` to the key |

Keep the wording of questions, options and explanations unchanged. In a supplied bank, never add an answer the source doesn't give.
