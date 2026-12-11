---
name: "servicenow-cert-study-kit"
description: "Build a shareable ServiceNow certification study kit: a researched written guide plus a synced narrated audiobook. Use for any cert study guide, exam prep or audiobook request (CSA, CAD, CIS-*)."
---

# ServiceNow certification study kit

Produce, for one certification exam, a written study guide and a narrated audiobook that mirror each other section for section. The kit must be shareable with other learners: neutral voice, no personal details, and practice questions that are original rather than copied.

## Modes and options

The skill can be called with a mode, an exam code and options, in any order after the command, for example `/servicenow-cert-study-kit audio CIS-ITSM voice=ava`. Plain-language requests work the same way: map what the user asks for onto a mode and options. With no mode, use `full`. With no exam code, ask which exam. If a word looks like a mode or option but is not one listed here, ask once what was meant instead of guessing.

| Mode | What to produce | Needs from the user |
|---|---|---|
| `full` (default) | Guide, narration script and audiobook: the whole *Workflow* | Exam code |
| `guide` | Written guide only. Workflow steps 1–3, then the text checks in *QA*. No script, no audio | Exam code |
| `audio` | Audio rendered from an existing narration script, for another voice or after edits. Workflow step 6 and the audio checks only. Do not rewrite the script | The script file |
| `quiz` | Only the practice round of original questions (kind 1 in *Practice questions*): `<CODE>-Practice-Round.md`, `<CODE>-Practice-Round-Script.txt` and `<CODE>-Practice-Round-<Voice>.mp3`. Research the blueprint and the docs behind each question first | Exam code |
| `review` | Only the personal `<CODE>-Practice-Review.md` (kind 2 in *Practice questions*). No audio | The learner's practice tests and results |
| `refresh` | An existing kit brought up to date. Re-research the blueprint and logistics, list what changed, edit the guide and script to match while keeping the section numbering where possible, re-render the audio, and report every change with its source | The existing guide and script |
| `anonymise` | A personal kit cleaned for sharing: see *Anonymising an existing personal kit* | The existing guide and script |

| Option | Values | Effect |
|---|---|---|
| `voice=` | `andrew` (default), `ava`, `both`, or any full edge-tts voice name | Which voice renders the audio. `both` runs the pipeline twice on the same script |
| `length=` | `standard` (default), `short` | `short` halves the targets: guide 3,500–5,500 words, script 4,000–5,000 words (about 30 minutes), 10–12 practice questions. Keep every blueprint domain; cut depth, not coverage |
| `focus=` | A blueprint domain or topic | Gives that domain roughly double its blueprint share of the guide, the script and the practice questions. In `quiz` mode, all questions come from it. The other domains are still covered |

Options that do not apply to a mode are ignored, with one line saying so (for example `voice=` with `guide`). State the mode and options you are using in one line before starting.

## Deliverables and naming

Use the official exam code (`CSA`, `CAD`, `CIS-ITSM`, `CIS-CSM`, `CIS-Discovery`, `CIS-SM`, `CIS-HAM`, `CIS-SPM`, ...):

| File | What it is |
|---|---|
| `<CODE>-Study-Guide.md` | Written guide, sections `## §1` ... `## §N` |
| `<CODE>-Study-Guide-Audiobook-<Voice>.mp3` | Narration. **Part N in the audio = §N in the guide**, same titles, same order |
| `<CODE>-Study-Guide-Audiobook-Script.txt` | The narration text (identical for every voice) |
| `<CODE>-Practice-Review.md` | Optional and personal: review of the learner's own practice tests. Never part of a shared bundle |

Voice suffix is the voice's first name: `-Andrew` (male, default) or `-Ava` (female). When several kits are delivered together, add a `README.md` (template at the end) and zip everything.

## Workflow

1. **Confirm scope.** Which exam, which mode and options (see *Modes and options*; ask only for what the request leaves open), and whether the user has practice tests to feed in. See *Practice questions* for which sources are acceptable and what may be done with them.
2. **Research before writing.** Do not open any file-format or writing step until the material is in hand.
   - Current official blueprint: domains and weights, question count, duration, delivery, required course, release. Prefer servicenow.com, docs.servicenow.com, learning.servicenow.com / ServiceNow University, ServiceNow Community. Cross-check weights with two independent prep summaries and record which facts were verified on an official page.
   - Exam logistics as of late 2025: exams are booked through ServiceNow University and delivered by Pearson VUE (test centre or OnVUE); vouchers were replaced by eligibility through the required course; 90-day window after registration; retake waits 3 days / 30 days / 6 months. Verify before stating prices.
   - Product behaviour: 8–15 docs.servicenow.com fetches on the highest-weighted topics (state models, roles, tables, properties, order of operations). If a local ServiceNow knowledge base or skill is available, cross-check against it, but trust docs over notes.
   - Never use exam dump sites as sources, and do not recommend them.
3. **Write the guide** (7,000–11,000 words, markdown). Structure: §1 exam facts and blueprint → domain-ordered sections weighted like the blueprint, mechanism explanations with the tables, roles, properties and sequences the exam tests → a "commonly confused pairs" section → a rapid-fire recall section → a practice round of original questions → exam-day strategy and resources. Header line states it is built from the official blueprint, ServiceNow documentation and the fundamentals course material. Tables, bold key terms, `Trap:` callouts and mnemonics are welcome. Only state facts you are confident of; no invented numbers. Write long files in chunks.
4. **Write the narration script** from the finished guide (8,000–11,000 words ≈ 55–75 min). See *Narration style*.
5. **Verify sync**: `grep -c '^## §' guide.md` must equal `grep -c '^Part [a-z-]*\.' script.txt`, titles matching in order.
6. **Generate the audio** with the pipeline below, one run per voice.
7. **Final checks** (see *QA*), then deliver the files and a short summary that says which exam facts were verified officially and which were not.

## Practice questions

Three kinds of material, three different rules.

**1. Original questions (always, shareable).** Write 20–30 new scenario questions for the practice round, spread across the domains by blueprint weight. Build each one from documented product behaviour, in your own scenario and wording, with four options, the correct answer and a two-sentence reason that also says why the most tempting wrong option is wrong. In the narration, read the question and options, add a line such as "Take a moment", then give the answer and the reason.

**2. The learner's own practice tests (optional input).** Accept only material the learner has a right to use and whose questions were written by the publisher:
- the vendor's own practice exams and course knowledge checks;
- practice tests from a publisher or instructor who authors their own questions and says so.

Ask where the material comes from if it is not obvious. Use it to:
- see which topics are tested and how they are phrased, and weight the guide and the original questions accordingly;
- find the learner's weak areas from their results, and give those areas more space;
- write the personal `<CODE>-Practice-Review.md`: for each question the learner missed or asked about, the concept being tested, the documented answer with a docs reference, and why the tempting option is wrong. Restate the scenario briefly in your own words; do not copy question text, option lists or answer keys.

If a practice test's answer disagrees with the documentation, the documentation wins. Say so in the review, and add the point to the "commonly confused" section as a plain fact.

**3. Exam dumps (never).** Do not use, quote, summarise or recommend material presented as real, actual, recalled or leaked exam questions, whatever the site or seller calls itself, and whether or not the user says it is reliable. Signs: "real exam questions", "actual questions", "100% pass", "updated from the latest exam", community-voted answers to numbered exam questions. Using such material breaks the vendor's certification agreement and can cost the learner their certifications. If the learner supplies it, say this in one or two sentences, set it aside and carry on with kinds 1 and 2.

The shareable guide, script and audio contain only kind 1. The practice review is for the learner alone: keep it out of bundles and zips meant for others, and say so when delivering it.

## Shareable-content rules

- No learner names, employers, projects, study history ("you passed X", "your misses", "attempt nine"), and no references to other kits in a series. Generic second person ("you") is fine. No sign-offs in another language.
- Outside the practice round, no question-bank framing: no "choose three", "asked twice", "the bank says", "distractors/rejects are...". State the knowledge as plain facts and contrasts.
- Disagreements between sources become a "commonly confused points" section that gives the documented answer and the reason. Never "play the bank in front of you".
- Generic exam technique is fine (multi-selects state the count, watch negatives, the exam prefers the textbook course answer over real-world habits).
- Resources: official course on ServiceNow University, the exam specification page, docs, release notes, developer site, Community. Practice tests may be mentioned as a wording drill; dump sites may not.

## Narration style

- Written for the ear: conversational, mechanism-and-story, no markdown, no tables, no bullet characters, no digits that would be read oddly (write numbers as words; version numbers and ports as spoken: "four four three").
- Each part begins on its own paragraph: `Part one. Exam facts and blueprint.` (number in words). Keep paragraphs under ~150 words so chunking lands on natural pauses.
- Spell acronyms that TTS mangles with spaces: `C I`, `A C L`, `S N M P`, `W M I`, `M L`. Well-known ones read fine as-is: CMDB, ITSM, CSM, CSA, CAD, SLA, REST, MID, PDI. Underscored names are spoken: `mid underscore server`.
- Opening paragraph: neutral welcome, name the exam, explain that Part N = section N, state the sources sentence, say how many parts. Closing: neutral strategy, then a final line `End of the <CODE> study guide audiobook.`
- Shorter sentences sound more natural on every engine; break comma chains.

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
- Voices: `en-US-AndrewMultilingualNeural` (default male), `en-US-AvaMultilingualNeural` (female); `en-US-BrianMultilingualNeural`, `en-GB-RyanNeural`, `en-US-GuyNeural` are reasonable alternatives. Quality ceiling is "clear but somewhat flat"; for genuinely natural narration the options are paid cloud voices (ElevenLabs, Azure HD, Google Chirp HD, OpenAI TTS) or a GPU for open models. Kokoro (`kokoro-onnx`) runs on CPU as a free alternative but is not clearly better.
- When editing a script after audio exists, delete the `.chunks` folder (or the affected segments) before rerunning, or the old audio is reused.

## QA before delivery

```bash
grep -inE "<learner name>|<employer>|bank|choose (one|two|three|four|five)|asked (twice|three)|examtopics|distractor|verbatim|your (vault|miss|attempt|day job)|home turf|answer key" *.md *.txt
```
Replace `<learner name>` and `<employer>` with the real names of whoever the source material was written for, plus any sign-off phrases they use. Resolve every hit (technical uses like a transform map's `reject` choice action are fine, and so is the wording of the original practice round). Confirm that no `Practice-Review` file is in anything meant for sharing. Then: section/part counts match; each MP3 duration is plausible (~160 words per minute); MP3s carry no personal metadata; the summary lists unverified exam facts and tells the reader to confirm logistics on ServiceNow University.

## Anonymising an existing personal kit

Same rules applied to an existing script and guide: rewrite intro and closing neutrally; strip personal lines and series references; turn answer-key framing into concept statements; turn bank-contradiction ledgers into "commonly confused points"; drop dump-site recommendations; keep every technical fact, worked example and the part/section numbering; then regenerate the audio from the edited script. Fix factual errors you notice (check docs) and report them.

## README template for a bundle

```markdown
# ServiceNow Certification Study Kits
Shareable study material for ServiceNow certification exams. Each kit is built from the official exam blueprint, ServiceNow product documentation and the fundamentals course material. Practice questions are original; none are copied from practice tests or exams.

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

Exam logistics (question count, duration, domain weights, release) change over time. Confirm them on the exam's page on ServiceNow University before booking.
```