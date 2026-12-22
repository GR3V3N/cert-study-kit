# Question video: how to build it

A narrated slide video: question, options, a pause to guess, the answer, the trap, then the idea behind it as a drawing that builds up with the voice. Every answer and explanation slide names the section of the sources document to open. `video-example/` is a complete small example; run the commands below on it to see how it works.

## Order of work
1. **Bank first.** The questions come from the exam's question bank by number, so the quiz and the video always agree. Use the supplied bank, the kit's bank, or write one (`question-writing.md`).
2. **Pick the questions:** 40 by default, 15 with `length=short`, or `questions=<n>`; split by blueprint weight; a mix of topics within each domain. All questions of the bank if it is smaller.
3. **Set the look** (*Theme*).
4. **Write `exam.json`** in a work folder and copy the bank there.
5. **Write one concept file per domain** (*Concept file*). If you can run agents in parallel, give each one domain (or two small ones), the full text of this file and of `question-writing.md`, the reference material, its question numbers and the topics of the other domains. Five at a time is plenty. Otherwise work domain by domain.
6. **Check:** `python3 scripts/build_video.py <work>/exam.json check d1`. It must say `PROBLEMS: 0`. Then open every contact sheet in `sheets/` and fix what is cramped, empty, tiny or misleading. When all files exist, check once without a domain and review facts, overlap and drawings across the set.
7. **Sample:** `... sample` renders the first question. Show it to the user as a preview of look and voice, and carry on; change course if they ask.
8. **Render:** `... encode`, in the background with a generous timeout. 40 questions give about 80 minutes of video and take 15 to 40 minutes. Rerun the same command after a failure; finished clips are reused.
9. **Sources:** `... sources` writes `<CODE>-Question-Video-Sources.md` with links and video times. Run it after `encode`. Where documents can be published, publish it there too.
10. **Verify:** take frames at five or more times listed in the sources file and see that they match, and that video and audio have the same length.

Do not run two commands on the same work folder at once: `check` redraws the frames that `encode` reads.

## exam.json
```json
{"code": "AZ-104", "name": "Microsoft Azure Administrator", "theme": {"brand": "#RRGGBB"}, "voice": "jenny", "bank": "AZ-104-Question-Bank.txt",
 "domains": [{"name": "exactly as in the bank", "weight": 20, "questions": 8, "file": "d1"}],
 "say": {"VNet": "V net"}}
```
`say` holds words the voice gets wrong. `KIT_VOICE=<name>` renders the same video in another voice under its own file name.

## Another language
1. `python3 scripts/build_video.py <work>/exam.json check --texts` prints every text the kit itself writes or says: `strings` (slides), `titles` (first and last slides), `spoken` (what the voice adds) and `document` (the sources document).
2. Translate all of it into `exam.json`, keep the `{marks}`, and set `lang` to the language code and `voice` to a voice of that language (full name from `edge-tts --list-voices`).
3. Write the bank and the concept files in the language. `check` then reports anything still in English, a voice that does not speak the language, and letters that no installed font has.

Any script works. For Japanese, Chinese, Korean, Arabic, Hebrew, Hindi, Thai and the like, install Pango's Python package first (`pip install pangocairocffi`) and have a font for the script, such as Noto Sans. Right-to-left text reads correctly, but the slides keep their left-to-right layout. Look at the sheets extra carefully in such languages.

## Concept file
```python
def d_topic(g): ...                       # the drawing, see below
C1 = dict(title="States the idea, max 48 characters", draw=d_topic,
    beats=[("Spoken text", 1, "Caption"), ("...", 2, "..."), ...],     # 3-5 beats, steps 1, 2, 3...
    q=dict(n=12,                          # number in the bank; question, options and answer are read from there
           why="Spoken: why it is right, 1-3 sentences", why_cap="On screen, max 110 characters",
           trap=(0, "Spoken: why this tempting option is wrong", "On screen, max 110 characters")),   # index of a wrong option
           # optional: say=, opts_say= when text reads badly aloud; scen=, opts= only to shorten a long supplied question for the slide
    refs=[("Page title", "Section heading", "https://...")],           # 2-3, pages you have read
    note="")                              # version caveats, why the other options fail
CONCEPTS = [C1, ...]                      # in order
```
- Spoken text: conversational, 25 to 45 words a beat, one idea each, a concrete example, numbers as words, no markdown. The first beat must not repeat the question.
- Captions: the takeaway, at most 90 characters.
- The title shows from the explanation on, never before the answer.

## Drawings: show what the learner would see at work
Ask what makes this idea clear, then pick. Not everything is a flow chart.

| The idea is about | Show |
|---|---|
| A setting, a policy, a record | `form`: the screen where it is set |
| Which rows, before and after | `list` |
| Where something is found | `nav` |
| Steps, approvals, a pipeline | `flow` |
| How tables or objects relate | `entity` + `arrow` |
| What code or a request must look like | `script` (light editor), `code` (dark: terminal, JSON, logs) |
| Which one when | `table` |
| Hierarchy or files | `tree` |
| Amounts | `bars` |
| A conversation, a prompt | `chat` |
| A decision by a person | `dialog` |
| Systems and traffic between them | `box`, `arrow`, `group` |

Use the product's own vocabulary and realistic records. Vary the mix from question to question.

The canvas is 24 wide and 12 high (one unit is 68 × 44 px). `at` is the step at which a part appears; it is never shown before the voice mentions it.
```python
g.form(id, x, y, w, h, "Loan", "LOAN0001021", [(label, value, at, "req ref ro hl good bad")], at=1, buttons=("Update",), cols=1)   # about 0.95 high per row + 1.6
g.list(id, x, y, w, h, "Loans", "Active = true", [(column, share)], [([cells], at, None | "good" | "bad" | "hl")], at=1, button="")  # 2.6 + 0.95 per row
g.nav(id, x, y, w, h, "typed text", [(indent, label, at, "" | "hl" | "good" | "bad" | "dim")], at=1)
g.flow(id, x, y, w, h, "Name", [("trigger" | "action" | "logic" | "subflow" | "end", label, note, at, "" | "hl" | "good" | "bad", indent)], at=1)   # 1.5 + 1.4 per step
g.entity(id, x, y, w, h, "Table", [(field, at, "" | "hl" | "good" | "bad" | "dim")], at=1)
g.script(id, x, y, w, h, "Title", [line | (line, at) | (line, at, "hl" | "good" | "bad" | "dim")], at=1);  g.code(id, x, y, w, h, lines, at=1, title="", light=False)
g.table(id, x, y, w, h, [(column, share)], [([cells], at, None | "good" | "bad" | "hl")], at=1)
g.tree(id, x, y, w, h, [(indent, name, "dir" | "file", at, tag, note)], at=1, title="");  g.bars(id, x, y, w, h, [(label, 0..1, value, at, "good" | "bad" | "accent")], at=1, title="")
g.chat(id, x, y, w, h, [("user" | "assistant" | "person", name, text, at, None | "good" | "bad" | "blue")], at=1);  g.dialog(id, x, y, w, h, title, [lines], at=1)
g.box(id, x, y, w, h, label, sub="", at=1, style="white" | "box" | "dark" | "accent" | "good" | "bad" | "blue");  g.arrow(from_id, to_id, "label", at=1);  g.group(...);  g.label(...)
```
Keep at least 0.9 between parts, and 2.2 (vertical) or 3.5 (horizontal) where an arrow carries a label. Green is right, red is wrong, yellow is the point being made. The check measures padding, gaps, overlaps, arrows through boxes and text under 20 px on every slide; it cannot judge whether a drawing is clear, so look.

## Theme
The slides should feel like the product the exam is about, so the learner recognises it. Choose the colour for each exam; none is built in, and none should be added to the skill.

1. **Find it.** Look up the main colour of the exam body or, better, of the product the exam is about: its brand page or press kit first, then its website. Do not rely on memory for the exact shade. If you cannot look it up, use your best knowledge and say so. If the user gave a colour, use that.
2. **Set it** in `exam.json`: `"theme": {"brand": "#RRGGBB"}`. A second, dark brand colour for the header is optional: `"second": "#RRGGBB"`. All other shades are worked out from it, with readable contrast; `python3 scripts/palette.py "#RRGGBB"` shows them. Any single key of `assets/themes/default.json` can be overridden next to `brand`, such as `nav_title` and `list_button`, the words on the menu and on lists.
3. **Right, wrong and highlight** always stay green, red and yellow. If the brand itself is such a red or green, frames and buttons turn dark by themselves.
4. **No brand that fits** (a general subject, or an exam body without a clear colour): `"theme": "neutral"`. For an exam without a product, such as project management, draw the documents of the trade: a register, a plan, a log.
5. **Tell the user** which colour you used and where it comes from, in one line.

A brand colour is a hint, not a costume: company names stay in normal text, smaller than the kit's own title. Never use logos, copied icons, mascots or screenshots, and keep the line that says the material is independent. The screens are simplified drawings that teach, not imitations of the product.

## When the bank was supplied
Use its questions word for word. If one is too long for a slide, shorten it with `scen` and `opts` without changing its meaning, or pick another. If the key disagrees with the reference material, leave the question out and tell the user. The video, like the quiz, is then for the learner alone unless they say they may share those questions.
