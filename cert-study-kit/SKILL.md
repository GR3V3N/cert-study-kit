---
name: "cert-study-kit"
description: "Build a shareable certification study kit for any exam with a public blueprint: a researched written guide plus a synced narrated audiobook, original practice questions and an interactive practice test built from the kit's question bank. Asks for missing context before building. Use for study guide, exam prep, audiobook or practice test requests (AWS, Azure, ServiceNow, PMP, CompTIA, ...)."
---

# Certification study kit

Produce, for one certification exam, a written study guide and a narrated audiobook that mirror each other section for section. The kit must be shareable with other learners: neutral voice, no personal details, and practice questions that are original rather than copied.

The method works for any exam whose body publishes what is tested (a blueprint, exam guide, syllabus or objectives list) and whose subject has authoritative reference material. Examples in this file use ServiceNow exams because that is where the method was developed; nothing depends on it. For a ServiceNow exam, also read `references/servicenow.md`.

## Terms used here

- **Exam body**: whoever owns the certification (a vendor such as AWS, Microsoft or ServiceNow, or an institute such as PMI, ISC2 or CompTIA).
- **Blueprint**: the exam body's official statement of domains and weights, whatever they call it.
- **Reference material**: the authoritative source for the subject itself. For a product exam that is the vendor's documentation and official course. For a standards or practice exam it is the published standard, framework or body of knowledge.
- **`<CODE>`**: the official exam code or short name, as the exam body writes it (`AZ-104`, `SAA-C03`, `CIS-ITSM`, `PMP`, `SY0-701`).

## Context first

The quality of a kit depends on the context behind it more than on anything else in this file. A kit built on a guessed exam version, an assumed experience level or unknown weak areas is long, generic and partly wrong. So before any research, check what you know and ask for what is missing.

**Essential context. Do not start without it; ask.**
- Which exam, exactly: exam body, name or code, and version if more than one is live. "The Azure exam" or "my ServiceNow cert" is not enough.
- The input files a mode needs: the script for `audio`, the existing kit for `refresh` and `anonymise`, the practice tests and results for `review`.
- Where supplied practice material comes from, when it is not obvious (see *Practice questions*).
- The blueprint or syllabus itself, if no official one can be found.

**Shaping context. Ask once if it is missing; proceed on stated defaults if the user does not answer.**
- Experience with the subject: new to it, works with it daily, or re-certifying. Default: some hands-on experience, first attempt.
- Weak and strong areas, from practice results or the user's own view. Default: weight purely by blueprint.
- Time until the exam and how the kit will be used (commute listening, last-week revision). Default: `length=standard`.
- Material the user already has: course notes, the official study guide, their own notes. Default: none.
- Voice, language and length, if not given as options. Defaults as in *Modes and options*.

**How to ask.**
- Read the request, the conversation and any attached files first. Never ask for something already given.
- Ask everything in one round, at most four questions, each with the default you will use if it goes unanswered. Use a multiple-choice question tool when one is available.
- Start research straight away on whatever is already certain; do not hold everything for an answer to a shaping question.
- If the user says to just go, or is not there to answer, proceed on the defaults for shaping context. Essential context still stops the work.
- Later, if research turns up a fork the user should decide (a retiring versus a new exam version, a blueprint that changed last month), stop and ask then instead of picking silently.

**How to use it.**
- Context steers weighting, depth and examples: more space for weak domains, less explanation of what the learner does daily, a short kit for a last-week revision.
- Context never appears in the kit. No names, employers, results or study history in the guide, script or audio (see *Shareable-content rules*). The only personal file is the practice review.
- Open the delivery summary with one line per assumption made, so the user can correct any of them and ask for a rebuild of the affected parts.

## Modes and options

The skill can be called with a mode, an exam code and options, in any order after the command, for example `/cert-study-kit audio AZ-104 voice=ava`. Plain-language requests work the same way: map what the user asks for onto a mode and options. With no mode, use `full`. With no exam, ask which exam. If a word looks like a mode or option but is not one listed here, ask once what was meant instead of guessing.

| Mode | What to produce | Needs from the user |
|---|---|---|
| `full` (default) | Guide, narration script, audiobook and practice test: the whole *Workflow* | Exam |
| `guide` | Written guide and practice test. Workflow steps 1–4 and 8, then the text checks in *QA*. No script, no audio | Exam |
| `audio` | Audio rendered from an existing narration script, for another voice or after edits. Workflow step 7 and the audio checks only. Do not rewrite the script | The script file |
| `quiz` | Only the practice round of original questions (kind 1 in *Practice questions*): `<CODE>-Practice-Round.md`, `<CODE>-Practice-Round-Script.txt` and `<CODE>-Practice-Round-<Voice>.mp3`, plus the practice test. Research the blueprint and the reference material behind each question first | Exam |
| `review` | Only the personal `<CODE>-Practice-Review.md` (kind 2 in *Practice questions*). No audio | The learner's practice tests and results |
| `refresh` | An existing kit brought up to date. Re-research the blueprint and logistics, list what changed, edit the guide and script to match while keeping the section numbering where possible, re-render the audio, rebuild the practice test, and report every change with its source | The existing guide and script |
| `anonymise` | A personal kit cleaned for sharing: see *Anonymising an existing personal kit* | The existing guide and script |

| Option | Values | Effect |
|---|---|---|
| `voice=` | `andrew` (default), `ava`, `both`, a first name from the voice list in *Audio pipeline*, or any full edge-tts voice name | Which voice renders the audio. `both` runs the pipeline twice on the same script, once with Andrew and once with Ava |
| `length=` | `standard` (default), `short` | `short` halves the targets: guide 3,500–5,500 words, script 4,000–5,000 words (about 30 minutes), 10–12 practice questions. Keep every blueprint domain; cut depth, not coverage |
| `focus=` | A blueprint domain or topic | Gives that domain roughly double its blueprint share of the guide, the script and the practice questions. In `quiz` mode, all questions come from it. The other domains are still covered |
| `lang=` | A language name or code (default: the language of the request) | Language of the guide, script and audio. Pick a matching voice with `edge-tts --list-voices`. Keep product names, exam terms and anything the exam shows on screen in the exam's own language |

Options that do not apply to a mode are ignored, with one line saying so (for example `voice=` with `guide`). State the mode and options you are using in one line before starting.

## Deliverables and naming

| File | What it is |
|---|---|
| `<CODE>-Study-Guide.md` | Written guide, sections `## §1` ... `## §N` |
| `<CODE>-Study-Guide-Audiobook-<Voice>.mp3` | Narration. **Part N in the audio = §N in the guide**, same titles, same order |
| `<CODE>-Study-Guide-Audiobook-Script.txt` | The narration text (identical for every voice) |
| `<CODE>-Practice-Test.html` | Interactive practice test, published as an artifact. Built automatically whenever the kit has a question bank |
| `<CODE>-Practice-Review.md` | Optional and personal: review of the learner's own practice tests. Never part of a shared bundle |

Voice suffix is the voice's first name: `-Andrew` (male, default) or `-Ava` (female). When several kits are delivered together, add a `README.md` (template at the end) and zip everything.

## Workflow

1. **Gather context.** Work through *Context first*: confirm the exam and its version (many exams have a current and a retiring version), the mode and options, and whether the user has practice tests to feed in; ask for whatever essential or shaping context is missing. See *Practice questions* for which sources are acceptable and what may be done with them.
2. **Build the exam profile.** Before any other research, establish the facts below from the exam body's own pages and write them down with the page each came from. If `references/` has a file for this exam body, start from it and verify what it says is still current.
   - Exam body, exact exam name, code and version; whether a newer version is announced.
   - The blueprint: domains and their weights.
   - Format: question count, question types (single answer, multi-select, performance-based, case study), duration, passing score if published.
   - Logistics: how it is booked and delivered, prerequisites or required courses, validity and renewal, retake rules. Verify prices before stating them, or leave them out.
   - Where the authoritative reference material lives, and the exam body's own preparation resources.
   - If no official blueprint can be found, say so and ask the user for the syllabus or exam guide. Do not build a kit on third-party guesses about what is tested.
3. **Research before writing.** Do not start writing until the material is in hand.
   - Cross-check the blueprint weights with two independent preparation summaries, and record which facts were verified on an official page and which were not.
   - Subject matter: 8–15 fetches of the reference material on the highest-weighted topics. Go for what such exams test: definitions and distinctions, defaults and limits, roles and permissions, sequences and orders of operation, which tool or approach fits which scenario.
   - If the reference material is paywalled or copyrighted (a published standard, a body of knowledge, a course book), work from what the user supplies and from public summaries by the exam body. Explain it in your own words; do not reproduce passages, tables or figures from it.
   - If the user has their own notes or a local knowledge base, cross-check against it, but trust the reference material over notes.
   - Never use exam dump sites as sources, and do not recommend them.
4. **Write the guide** (7,000–11,000 words, markdown). Structure: §1 exam facts and blueprint → domain-ordered sections weighted like the blueprint, explaining mechanisms and the specifics the exam tests → a "commonly confused pairs" section → a rapid-fire recall section → a practice round of original questions → exam-day strategy and resources. The header line states what the guide is built from (the official blueprint and the named reference material). Tables, bold key terms, `Trap:` callouts and mnemonics are welcome. Only state facts you are confident of; no invented numbers. Write long files in chunks.
5. **Write the narration script** from the finished guide (8,000–11,000 words ≈ 55–75 min). See *Narration style*.
6. **Verify sync**: `grep -c '^## §' guide.md` must equal `grep -c '^Part [a-z-]*\.' script.txt`, titles matching in order.
7. **Generate the audio** with the pipeline below, one run per voice.
8. **Build the practice test** from the question bank and publish it as an artifact, without asking first. See *Interactive practice test*.
9. **Final checks** (see *QA*), then deliver the files and a short summary that lists the assumptions made about missing context, and says which exam facts were verified officially and which were not.

## Practice questions

Three kinds of material, three different rules.

**1. Original questions (always, shareable).** Write 20–30 new questions for the practice round, spread across the domains by blueprint weight and in the question styles the exam uses. Build each one from the reference material, in your own scenario and wording, with the options, the correct answer and a two-sentence reason that also says why the most tempting wrong option is wrong. In the narration, read the question and options, add a line such as "Take a moment", then give the answer and the reason.

**2. The learner's own practice tests (optional input).** Accept only material the learner has a right to use and whose questions were written by the publisher:
- the exam body's own practice exams, sample questions and course knowledge checks;
- practice tests from a publisher or instructor who authors their own questions and says so.

Ask where the material comes from if it is not obvious. Use it to:
- see which topics are tested and how they are phrased, and weight the guide and the original questions accordingly;
- find the learner's weak areas from their results, and give those areas more space;
- write the personal `<CODE>-Practice-Review.md`: for each question the learner missed or asked about, the concept being tested, the correct answer with a pointer to the reference material, and why the tempting option is wrong. Restate the scenario briefly in your own words; do not copy question text, option lists or answer keys.

If a practice test's answer disagrees with the reference material, the reference material wins. Say so in the review, and add the point to the "commonly confused" section as a plain fact.

**3. Exam dumps (never).** Do not use, quote, summarise or recommend material presented as real, actual, recalled or leaked exam questions, whatever the site or seller calls itself, and whether or not the user says it is reliable. Signs: "real exam questions", "actual questions", "100% pass", "updated from the latest exam", community-voted answers to numbered exam questions. Using such material breaks the exam body's candidate agreement and can cost the learner their certifications. If the learner supplies it, say this in one or two sentences, set it aside and carry on with kinds 1 and 2.

The shareable guide, script and audio contain only kind 1. The practice review is for the learner alone: keep it out of bundles and zips meant for others, and say so when delivering it.

## Interactive practice test

A standard output of `full`, `guide`, `quiz` and `refresh`, whenever a question bank for the exam is available. Do not offer it or wait to be asked: build it and publish it with the rest of the kit.

The page lets the learner set the number of questions with a slider. Every new test draws a fresh random set, split across the domains by blueprint weight, with the answer options shuffled. It has a guided mode, an exam mode with an optional timer, scores by domain, a drill for missed questions and attempt history.

1. **Take the question bank as given.** It is prepared outside this workflow and normally holds around 120 original questions with an answer key. Look for it in the conversation, the attached files and the working folder. Do not write, extend, trim or reword it, and do not put the guide's shorter practice round in its place. The rule on dumps in *Practice questions* applies to it too.
   - No bank: deliver the rest of the kit and say in one line that the practice test needs the question bank. If the bank arrives later, build the test then.
2. **Build:** `node scripts/build_test.mjs <bank file> <CODE>-Practice-Test.html` (path relative to this skill's folder). It prints the number of questions, the domains and their weights, and stops if any question cannot be read.
   - If it stops, or no weights are listed, correct the layout in a copy, following `references/question-bank-format.md`, and take missing weights from §1. Change layout only, never wording or answers. If the source has no answer for a question, leave that question out of the copy and report its number.
   - Quality notes do not stop the build. Pass them on in the summary; do not act on them.
   - Without Node: copy `assets/practice-test.html`, paste the bank into the empty `bank-source` script tag with every `</` written as `<\/`, and set the `<title>`.
3. **Publish the page as an HTML artifact**, titled `<CODE> practice test`. Where artifacts are unavailable, deliver the file. When a kit is refreshed, update the same artifact, so that the learner's history stays with it.
4. **In the delivery summary**, say how many questions were read, that the 70% target is a placeholder and not the pass mark, and that history stays in the learner's own browser unless exported.

## Shareable-content rules

- No learner names, employers, projects, study history ("you passed X", "your misses", "attempt nine"), and no references to other kits in a series. Generic second person ("you") is fine. No sign-offs in another language.
- Outside the practice round, no question-bank framing: no "choose three", "asked twice", "the bank says", "distractors are...". State the knowledge as plain facts and contrasts.
- Disagreements between sources become a "commonly confused points" section that gives the documented answer and the reason. Never "play the bank in front of you".
- Generic exam technique is fine (multi-selects state the count, watch negatives, the exam prefers the official textbook answer over real-world habits).
- Resources: the exam body's own course, exam page, documentation or standard, and community. Practice tests may be mentioned as a wording drill; dump sites may not.

## Narration style

- Written for the ear: conversational, mechanism-and-story, no markdown, no tables, no bullet characters, no digits that would be read oddly (write numbers as words; version numbers and ports as spoken: "four four three").
- Each part begins on its own paragraph: `Part one. Exam facts and blueprint.` (number in words). Keep paragraphs under ~150 words so chunking lands on natural pauses.
- Acronyms: text-to-speech reads some as words and mangles others. Put spaces between the letters of the ones it mangles (`A C L`, `S N M P`, `I A M`), and leave alone the ones that are spoken as words or read fine (`REST`, `SLA`, `NATO`). When unsure, spell it out; a spelled acronym always reads correctly. Names with symbols are spoken: `mid underscore server`, `dot env`.
- Opening paragraph: neutral welcome, name the exam, explain that Part N = section N, state the sources sentence, say how many parts. Closing: neutral strategy, then a final line `End of the <CODE> study guide audiobook.`
- Shorter sentences sound more natural on every engine; break comma chains.
- In a language other than English, keep the `Part <number in English words>.` opener on its own line before the translated title, because the audio script and the sync check split on it.

## Audio pipeline (edge-tts, free)

Setup (once per machine):
```bash
pip install -q edge-tts --break-system-packages
pip install -q --force-reinstall certifi --break-system-packages
# Behind a TLS-inspecting proxy, append its CA bundle to certifi or edge-tts fails silently.
# Set CA to your proxy's bundle; /root/.ccr/ca-bundle.crt is where Claude's cloud sandbox keeps one.
CA=/root/.ccr/ca-bundle.crt
[ -f "$CA" ] && { C=$(python3 -c "import certifi;print(certifi.where())"); printf '\n' >> "$C"; cat "$CA" >> "$C"; printf '\n' >> "$C"; }
# Smoke test:
edge-tts --voice en-US-AndrewMultilingualNeural --rate=+4% --text "Voice check." --write-media t.mp3 && ffprobe -v error -show_entries format=duration -of csv=p=0 t.mp3
```

Run the bundled script: `TTS_VOICE=<voice> python3 scripts/make_audio.py script.txt out.mp3 <seconds budget>` (path relative to this skill's folder; needs `ffmpeg` and `ffprobe` on PATH). It splits on part boundaries and ~450-word chunks, renders three at a time with retries, validates each chunk's duration against its word count, is resumable (rerun to finish segments listed under `REMAINING`), and concatenates losslessly with ffmpeg.

Operational notes:
- Run each book in the background with a generous timeout; a 60–75 minute book takes 20–40 minutes. Two parallel lanes are fine; more invites throttling.
- The free service throttles after heavy use (`NoAudioReceived`, empty files, a single voice refused for a while). The script's retries and resumability handle it: just rerun the same command until it prints `DONE`.
- If the speech service cannot be reached from where you are running, deliver the guide and the script, say that the audio step could not run, and give the user the one-line command to render it on their own machine.
- Voices: `en-US-AndrewMultilingualNeural` (default male), `en-US-AvaMultilingualNeural` (female). Good alternatives for long narration: `en-US-BrianMultilingualNeural`, `en-US-EmmaMultilingualNeural`, `en-GB-RyanNeural`, `en-GB-SoniaNeural`, `en-AU-WilliamMultilingualNeural`, `en-AU-NatashaNeural`, `en-IN-NeerjaNeural`. A first name in `voice=` maps to the matching entry here.
- The service has over 300 voices and the list changes. `edge-tts --list-voices` prints the current one; filter by language code (`| grep da-DK`). Microsoft's browsable catalogue is at https://learn.microsoft.com/azure/ai-services/speech-service/language-support?tabs=tts, but it includes paid-only voices, so the command is the authority on what works here. When the user asks for a voice, accent or language not listed here, run it, offer two or three matches, and confirm the choice with the one-line smoke test before rendering a book. If the user asks what voices exist, show the filtered list instead of answering from memory.
- Quality ceiling is "clear but somewhat flat"; for genuinely natural narration the options are paid cloud voices (ElevenLabs, Azure HD, Google Chirp HD, OpenAI TTS) or a GPU for open models. Kokoro (`kokoro-onnx`) runs on CPU as a free alternative but is not clearly better.
- When editing a script after audio exists, delete the `.chunks` folder (or the affected segments) before rerunning, or the old audio is reused.

## QA before delivery

```bash
grep -inE "<learner name>|<employer>|bank|choose (one|two|three|four|five)|asked (twice|three)|examtopics|distractor|verbatim|your (vault|miss|attempt|day job)|home turf|answer key" *.md *.txt
```
Replace `<learner name>` and `<employer>` with the real names of whoever the source material was written for, plus any sign-off phrases they use. Resolve every hit (ordinary technical uses of a matched word are fine, and so is the wording of the original practice round and the question bank). Confirm that no `Practice-Review` file is in anything meant for sharing. Then: section/part counts match; each MP3 duration is plausible (~160 words per minute); MP3s carry no personal metadata; the summary lists unverified exam facts and tells the reader to confirm logistics on the exam body's own page.

## Anonymising an existing personal kit

Same rules applied to an existing script and guide: rewrite intro and closing neutrally; strip personal lines and series references; turn answer-key framing into concept statements; turn bank-contradiction ledgers into "commonly confused points"; drop dump-site recommendations; keep every technical fact, worked example and the part/section numbering; then regenerate the audio from the edited script. Fix factual errors you notice (check the reference material) and report them.

## Adding an exam body profile

A profile is optional. It saves research time and records quirks for an exam body the user returns to. Put it in `references/<exam-body>.md` with: exam codes, official sources in order of trust, booking and retake logistics with the date they were checked, what the exams tend to test, and acronyms the voice mangles. `references/servicenow.md` is the worked example. Treat every profile as a starting point to verify, not as current fact.

## README template for a bundle

```markdown
# <Exam body> Certification Study Kits
Shareable study material for <exam body> certification exams. Each kit is built from the official exam blueprint and <the reference material>. Practice questions are original; none are copied from practice tests or exams.

## Naming
| File | What it is |
|---|---|
| `<CODE>-Study-Guide.md` | Written study guide, numbered sections |
| `<CODE>-Study-Guide-Audiobook-Andrew.mp3` | Narrated edition, male voice. Part N = §N |
| `<CODE>-Study-Guide-Audiobook-Ava.mp3` | Same narration, female voice |
| `<CODE>-Study-Guide-Audiobook-Script.txt` | The narration text |

## Kits
| Code | Exam | Audiobook | Written guide |
|---|---|---|---|
| ... | ... | NN min, N parts | N sections |

Exam logistics (question count, duration, domain weights, version) change over time. Confirm them on the exam body's own page before booking.
```
