# ServiceNow Certification Study Kit — a Claude skill

A [Claude skill](https://support.claude.com/en/articles/12512180-use-skills-in-claude) that turns "I'm studying for CIS-ITSM" into a complete study kit:

- **A written study guide** (7,000–11,000 words) researched from the official exam blueprint and ServiceNow product documentation.
- **A narrated audiobook** (roughly 55–75 minutes) that mirrors the guide section for section, so Part 3 in your ears is §3 on the page.
- **The narration script**, so you can regenerate the audio in another voice.

It works for any ServiceNow exam with a public blueprint: CSA, CAD, and the CIS family (ITSM, CSM, Discovery, Service Mapping, HAM, SPM, and so on).

## Why

Reading a study guide takes desk time. Listening works on a commute, a run or while doing the dishes. Having both, in the same order with the same section titles, means you can listen first and then look up the part you did not catch.

## What the skill makes Claude do

1. Confirm the exam and the voice.
2. Research the current blueprint (domains, weights, question count, duration) and the product behaviour behind the highest-weighted topics, from official ServiceNow sources.
3. Write the guide, weighted like the blueprint, with a "commonly confused pairs" section, a rapid-fire recall section and a practice round of 20–30 original questions with explained answers.
4. Rewrite it for the ear as a narration script: no tables, numbers as words, acronyms spelled the way a text-to-speech voice needs them.
5. Check that the guide and the script have the same parts in the same order.
6. Render the audio with [`edge-tts`](https://github.com/rany2/edge-tts) (free, no account) and join it with ffmpeg.
7. Run a final check and tell you which exam facts were verified on an official page and which were not.

## What it deliberately does not do

- **No exam dumps.** Claude will not use material presented as real, recalled or leaked exam questions, even if you supply it. That material breaks ServiceNow's certification agreement and can cost you your certifications.
- **No copied practice tests.** Questions, option lists and answer keys from practice tests are never reproduced.
- **No personal details.** Kits are written in a neutral voice so you can pass them on to a colleague.
- **No guarantee.** This is a study aid, not a replacement for the official course, hands-on time in a personal developer instance, or the exam's own page.

## Practice questions

- **Original questions, in every kit.** Claude writes new scenario questions from documented product behaviour. In the audiobook each one is read out, followed by a pause, the answer and the reason.
- **Your own practice tests, optional.** If you have the vendor's practice exam or practice tests from a publisher who writes their own questions, hand them to Claude along with your results. Claude uses them to weight the kit towards what is tested and towards your weak areas, and writes you a personal `<CODE>-Practice-Review.md` that explains the concept behind each question you missed, checked against the documentation. The review is for you alone and stays out of anything you share.

## Install

### Claude (web, desktop, mobile)

1. Download `servicenow-cert-study-kit.zip` from the [latest release](../../releases/latest), or zip the `servicenow-cert-study-kit` folder from this repo yourself. The zip must contain the folder, not just the files inside it.
2. In Claude, make sure code execution and file creation is switched on.
3. Go to **Customize > Skills**, add a skill, choose to upload one, and pick the zip.

Menus move from time to time. If these steps do not match what you see, follow Anthropic's own guide: [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

### Claude Code

```bash
git clone https://github.com/GR3V3N/cert-study-kit.git
cp -r cert-study-kit/servicenow-cert-study-kit ~/.claude/skills/
```

## Use

Ask in plain language:

> Build me a study kit for CIS-Discovery, female voice.

> I'm taking the CSA next month. Make the study guide and the audiobook.

### Modes and options

Type a mode and options after the slash command, or just say the same thing in plain language.

```
/servicenow-cert-study-kit CIS-Discovery voice=both
/servicenow-cert-study-kit guide CSA length=short
/servicenow-cert-study-kit quiz CIS-ITSM focus="Incident Management"
/servicenow-cert-study-kit audio voice=ava        (with your script attached)
```

| Mode | What you get |
|---|---|
| `full` (default) | Guide, script and audiobook |
| `guide` | Written guide only |
| `audio` | An existing script rendered again, for another voice or after edits |
| `quiz` | Only the practice round of original questions, as text and audio |
| `review` | A personal review built from your own practice tests and results |
| `refresh` | An existing kit checked against the current blueprint and updated |
| `anonymise` | A personal kit cleaned so it can be shared |

| Option | Values |
|---|---|
| `voice=` | `andrew` (default), `ava`, `both`, or a full edge-tts voice name |
| `length=` | `standard` (about an hour, default) or `short` (about 30 minutes) |
| `focus=` | A blueprint domain or topic to give extra depth |

A full kit takes a while. The research and writing come first, and a 60–75 minute audiobook then needs 20–40 minutes to render.

You get three files, named by the official exam code:

| File | What it is |
|---|---|
| `<CODE>-Study-Guide.md` | Written guide, sections §1 … §N |
| `<CODE>-Study-Guide-Audiobook-<Voice>.mp3` | Narration. Part N = §N |
| `<CODE>-Study-Guide-Audiobook-Script.txt` | The narration text |

## Requirements for the audio step

- Python 3 with `edge-tts` (`pip install edge-tts`)
- `ffmpeg` and `ffprobe` on the PATH
- Network access to Microsoft's online speech service, which `edge-tts` calls

If Claude runs somewhere that cannot reach that service, you still get the guide and the script. Render the audio on your own machine afterwards:

```bash
pip install edge-tts
TTS_VOICE=en-US-AvaMultilingualNeural \
  python3 servicenow-cert-study-kit/scripts/make_audio.py CIS-ITSM-Study-Guide-Audiobook-Script.txt CIS-ITSM-Study-Guide-Audiobook-Ava.mp3
```

The script is resumable. The free voice service throttles after heavy use, so if it prints `REMAINING`, run the same command again until it prints `DONE`.

### Voices

| Voice | `TTS_VOICE` |
|---|---|
| Andrew (male, default) | `en-US-AndrewMultilingualNeural` |
| Ava (female) | `en-US-AvaMultilingualNeural` |
| Brian | `en-US-BrianMultilingualNeural` |
| Ryan (British) | `en-GB-RyanNeural` |

The voices are clear but a little flat. For more natural narration, feed the script to a paid voice service of your choice.

## Check before you book

Exam logistics (question count, duration, domain weights, price, release) change. Always confirm them on the exam's page on ServiceNow University. Claude can also get product facts wrong, so treat the guide as a study aid and check anything surprising against the ServiceNow documentation.

## Repository layout

```
servicenow-cert-study-kit/        the skill (this folder is what you install)
├── SKILL.md                      instructions Claude follows
└── scripts/make_audio.py         script-to-MP3 renderer
```

## Adapting it

The method is not specific to ServiceNow. Swap the source list, the naming and the acronym table in `SKILL.md` and it will build kits for other certification programmes. Pull requests and forks are welcome.

## Disclaimer

This is an independent community project. It is not affiliated with, endorsed by or sponsored by ServiceNow, Anthropic or Microsoft. ServiceNow and the certification names are trademarks of ServiceNow, Inc. `edge-tts` is a third-party library that uses Microsoft Edge's online read-aloud service; check that your use of the generated audio fits that service's terms.

## License

[MIT](LICENSE)
