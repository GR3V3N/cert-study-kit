# Certification Study Kit — a Claude skill

A [Claude skill](https://support.claude.com/en/articles/12512180-use-skills-in-claude) that turns "I'm studying for AZ-104" into study material for that exam. One slash command, and you pick what you need:

```
/cert-study-kit AZ-104            guide, audiobook and quiz
/cert-study-kit quiz AZ-104       only the interactive quiz
/cert-study-kit video AZ-104      narrated question video with drawings
/cert-study-kit guide AZ-104      only the written guide, plus the quiz
```

- **A written study guide** (7,000–11,000 words) researched from the official exam blueprint and the authoritative reference material for the subject.
- **A narrated audiobook** (roughly 55–75 minutes) that mirrors the guide section for section, so Part 3 in your ears is §3 on the page.
- **An interactive quiz**: choose how many questions with a slider, and every test is a new random draw balanced by blueprint weight.
- **A question video** (about 80 minutes for 40 questions): you see and hear the question, get a pause to guess, then the answer, the trap, and the idea behind it as a drawing that builds up with the voice. The slides follow the look and vocabulary of the product the exam is about, and point to a document with the sources.
- **The question bank and the narration script**, so you can rebuild any of it, for example in another voice.

Everything comes from one set of checked questions and one body of research, so the parts agree with each other.

| Question video | Quiz |
|---|---|
| ![A slide from a question video](docs/video.png) | ![A question in the quiz](docs/quiz.png) |

The more context you give it, the better the kit. If something important is missing, the skill asks before it builds.

## Which exams

Any certification whose exam body publishes what is tested (a blueprint, exam guide, syllabus or objectives list) and whose subject has reference material Claude can read: vendor exams such as AWS, Microsoft, Google Cloud, Salesforce and ServiceNow, and institute exams such as CompTIA, PMI and ISC2.

Samples have so far been made for ServiceNow, Claude, Azure, AWS, NVIDIA, Google Cloud, Security+ and PMP exams. These are examples of what it has been tried with, not a list of what it supports.

The method was developed on ServiceNow exams (CSA, CAD and the CIS family), so that is the best-tested path, and the skill ships with a ServiceNow profile as a worked example. For other exam bodies Claude builds the profile from the official pages at the start of each kit. Where the reference material is paywalled, such as a published standard, Claude works from what you supply and explains it in its own words.

## Why

Reading a study guide takes desk time. Listening works on a commute, a run or while doing the dishes. Having both, in the same order with the same section titles, means you can listen first and then look up the part you did not catch.

## What the skill makes Claude do

1. Check the context it has, and ask you for what is missing: the exact exam and version, your experience, your weak areas, how long you have.
2. Build an exam profile from the exam body's own pages: domains and weights, question types, duration, booking and retake rules, and where the reference material lives.
3. Research the subject behind the highest-weighted domains from that reference material.
4. Take your question bank if you have one, or write an original one and check it against the reference material.
5. Write the guide, weighted like the blueprint, with a "commonly confused pairs" section, a rapid-fire recall section and a practice round of 20–30 original questions.
6. Rewrite it for the ear as a narration script: no tables, numbers as words, acronyms spelled the way a text-to-speech voice needs them.
7. Check that the guide and the script have the same parts in the same order.
8. Render the audio with [`edge-tts`](https://github.com/rany2/edge-tts) (free, no account) and join it with ffmpeg.
9. Build the interactive quiz from the same questions and publish it as an artifact.
10. Run a final check and tell you which exam facts were verified on an official page and which were not.

## What it deliberately does not do

- **No exam dumps.** Claude will not use material presented as real, recalled or leaked exam questions, even if you supply it. That material breaks the exam body's candidate agreement and can cost you your certifications.
- **No copied practice tests.** What Claude writes is original. If you hand in a question bank of your own, the quiz and the video made from it stay with you unless you say they may be shared.
- **No personal details.** Kits are written in a neutral voice so you can pass them on to a colleague.
- **No guarantee.** This is a study aid, not a replacement for the official course, hands-on practice, or the exam's own page.

## The questions

- **You have a question bank or practice questions?** Hand them in. The quiz and the video use them word for word. They must be questions you have the right to use. The layout is described in [`question-bank-format.md`](cert-study-kit/references/question-bank-format.md); Claude can convert other layouts.
- **You have none?** Claude writes an original bank: new scenarios, checked against the reference material, split by blueprint weight, with correct answers that are not given away by their length or letter.
- **You have practice test results?** Claude uses them to weight the kit towards your weak areas, and with `review` writes you a personal `<CODE>-Practice-Review.md` that explains the concept behind each question you missed. The review is for you alone and stays out of anything you share.

## Install

### Claude (web, desktop, mobile)

1. Download `cert-study-kit.zip` from the [latest release](../../releases/latest), or zip the inner `cert-study-kit` folder from this repo yourself. The zip must contain the folder, not just the files inside it.
2. In Claude, make sure code execution and file creation is switched on.
3. Go to **Customize > Skills**, add a skill, choose to upload one, and pick the zip.

Menus move from time to time. If these steps do not match what you see, follow Anthropic's own guide: [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

### Claude Code

```bash
git clone https://github.com/GR3V3N/cert-study-kit.git
cp -r cert-study-kit/cert-study-kit ~/.claude/skills/
```

## Give it context

This matters more than any option. A kit built on "make me an Azure study guide" is generic. A kit built on real context spends its hour on what you need.

Worth telling it up front:

- **The exact exam and version**, by code if you know it.
- **Your experience**: new to the subject, working with it daily, or re-certifying.
- **Your weak and strong areas**, or your practice test results.
- **When the exam is** and how you will use the kit, for example listening on a commute.
- **What you already have**: a question bank, course notes, the official study guide, your own notes.

A request with good context:

> Build a study kit for AZ-104. I've been an Azure admin for two years, so go light on compute and storage. I'm weak on networking and identity. Exam is in three weeks, I'll listen on my commute. Attached are my results from Microsoft's practice assessment.

If you leave things out, the skill asks once, with a default for each question, and carries on with those defaults if you tell it to just go. It will not start without knowing exactly which exam you mean. Your context shapes the kit but is never written into it, so the result stays shareable.

## Use

Ask in plain language:

> Build me a study kit for the AWS Solutions Architect Associate, female voice.

> I'm taking the ServiceNow CSA next month. Make the study guide and the audiobook.

> Quiz me on Security+. Here is my question bank.

> Make an explanation video with 20 questions for the AWS Cloud Practitioner exam.

### Modes and options

Type a mode and options after the slash command, or just say the same thing in plain language.

```
/cert-study-kit AZ-104 voice=both
/cert-study-kit guide CSA length=short
/cert-study-kit quiz SY0-701 focus="Security Operations"
/cert-study-kit video SAA-C03 questions=20 voice=andrew
/cert-study-kit AZ-104 lang=danish
/cert-study-kit audio voice=emma       (with your script attached)
```

| Mode | What you get |
|---|---|
| `full` (default) | Guide, script, audiobook and quiz. Offers the video at the end |
| `guide` | Written guide and quiz, no audio |
| `quiz` | Only the interactive quiz |
| `video` | Only the narrated question video, with a document of answers, sources and times |
| `audio` | An existing script rendered again, for another voice or after edits |
| `review` | A personal review built from your own practice tests and results |
| `refresh` | An existing kit checked against the current blueprint and updated |
| `anonymise` | A personal kit cleaned so it can be shared |

| Option | Values |
|---|---|
| `voice=` | Any first name from the voice table, a full edge-tts voice name, or `both` (Andrew and Jenny). Default: Andrew for the audiobook, Jenny for the video |
| `questions=` | How many questions. Default 60 for a bank Claude writes, 40 for a video |
| `theme=` | Colour of the video and the quiz: `#RRGGBB`, a brand or `neutral`. By default Claude looks up a colour that fits your exam |
| `length=` | `standard` (about an hour, default) or `short` (about 30 minutes, 15 questions in a video) |
| `focus=` | A blueprint domain or topic to give extra depth |
| `lang=` | Language of the whole kit: guide, audiobook, quiz, video and sources document. Defaults to the language you ask in. The quiz page is ready in English, Danish, German and Spanish, and Claude translates it for any other language |

A full kit takes a while. The research and writing come first, and a 60–75 minute audiobook then needs 20–40 minutes to render. A 40-question video usually needs 30 to 60 minutes on its own and uses much more of your Claude plan than the other modes, so it is only made when you ask for it.

You get these, named by the official exam code:

| File | What it is |
|---|---|
| `<CODE>-Study-Guide.md` | Written guide, sections §1 … §N |
| `<CODE>-Study-Guide-Audiobook-<Voice>.mp3` | Narration. Part N = §N |
| `<CODE>-Study-Guide-Audiobook-Script.txt` | The narration text |
| `<CODE>-Question-Bank.txt` | The questions with answers and reasons |
| `<CODE>-Practice-Test.html` | Interactive quiz, published as an artifact in Claude |
| `<CODE>-Question-Video-<Voice>.mp4` | Question video (`video` mode) |
| `<CODE>-Question-Video-Sources.md` | Answers, links and video times. The slides name the section to open |

### The quiz

Set the number of questions with the slider, then pick guided mode (answer and reason after each question) or exam mode (optional timer, flagging, score at the end). Each test is a new random draw, split across the domains by blueprint weight. Missed questions collect for a drill. Your history stays in the browser you use; *Export history* moves it to another.

To rebuild the page yourself after the bank changes (needs Node.js):

```bash
node cert-study-kit/scripts/build_test.mjs AZ-104-Question-Bank.txt AZ-104-Practice-Test.html
```

### The video

To see how it works, render the small example that ships with the skill:

```bash
cp -r cert-study-kit/references/video-example my-video
python3 cert-study-kit/scripts/build_video.py my-video/exam.json check     # draws the slides and measures them
python3 cert-study-kit/scripts/build_video.py my-video/exam.json encode    # about 9 minutes of video
python3 cert-study-kit/scripts/build_video.py my-video/exam.json sources
```

Another voice without changing anything else: put `KIT_VOICE=andrew` in front. Another look: add a colour file, see [`video.md`](cert-study-kit/references/video.md).

## Requirements for audio and video

- Python 3 with `edge-tts` (`pip install edge-tts`)
- `ffmpeg` and `ffprobe` on the PATH
- For the video also Node.js and `cairocffi` (`pip install cairocffi`, which needs the cairo library), and preferably the Inter font
- Network access to Microsoft's online speech service, which `edge-tts` calls

If Claude runs somewhere that cannot reach that service, you still get the guide and the script. Render the audio on your own machine afterwards:

```bash
pip install edge-tts
TTS_VOICE=jenny \
  python3 cert-study-kit/scripts/make_audio.py AZ-104-Study-Guide-Audiobook-Script.txt AZ-104-Study-Guide-Audiobook-Jenny.mp3
```

The script is resumable. The free voice service throttles after heavy use, so if it prints `REMAINING`, run the same command again until it prints `DONE`.

### Voices

A selection that works well for long narration:

| Voice | Accent | `TTS_VOICE` |
|---|---|---|
| Andrew (male, default for audiobooks) | US | `en-US-AndrewMultilingualNeural` |
| Jenny (female, default for videos) | US | `en-US-JennyNeural` |
| Ava (female) | US | `en-US-AvaMultilingualNeural` |
| Brian (male) | US | `en-US-BrianMultilingualNeural` |
| Emma (female) | US | `en-US-EmmaMultilingualNeural` |
| Ryan (male) | British | `en-GB-RyanNeural` |
| Sonia (female) | British | `en-GB-SoniaNeural` |
| William (male) | Australian | `en-AU-WilliamMultilingualNeural` |
| Natasha (female) | Australian | `en-AU-NatashaNeural` |
| Neerja (female) | Indian | `en-IN-NeerjaNeural` |

Use the first name (`voice=emma`) or the full name. You can always render the same audiobook or video again in another voice.

#### Finding more voices

**Browse online:** Microsoft's [Language and voice support](https://learn.microsoft.com/azure/ai-services/speech-service/language-support?tabs=tts) page lists the voices by language (choose the "Text to speech" tab). That page covers Microsoft's whole paid catalogue, and the free service used here offers a subset of it, so check that a voice you pick there also shows up in the command below.

**The exact list for this tool:** the free service offers over 300 voices in many languages, and the list changes, so ask the tool itself:

```bash
pip install edge-tts
edge-tts --list-voices                 # everything
edge-tts --list-voices | grep en-      # English only
edge-tts --list-voices | grep da-DK    # one language, here Danish
```

Voice names start with a language and region code, for example `da-DK-ChristelNeural`. Try one before rendering a whole book:

```bash
edge-tts --voice en-GB-SoniaNeural --text "This is how I sound." --write-media test.mp3
```

You can also just ask Claude: "list the available Danish voices" or "render a ten-second sample of three British voices".

The voices are clear but a little flat. For more natural narration, feed the script to a paid voice service of your choice.

## Check before you book

Exam logistics (question count, duration, domain weights, price, version) change. Always confirm them on the exam body's own page. Claude can also get facts wrong, so treat the guide as a study aid and check anything surprising against the official reference material.

## Repository layout

```
cert-study-kit/                   the skill (this inner folder is what you install)
├── SKILL.md                      instructions Claude follows
├── assets/
│   ├── practice-test.html        template for the quiz
│   ├── themes/                   the neutral look; the exam's own colour goes on top
│   └── ui/                       quiz page texts in Danish, German and Spanish
├── references/
│   ├── question-bank-format.md   layout the quiz and the video read
│   ├── question-writing.md       rules for writing a bank
│   ├── video.md                  how a question video is built
│   ├── video-example/            small complete example
│   └── servicenow.md             exam body profile, the worked example
└── scripts/
    ├── build_test.mjs            question bank to quiz
    ├── build_video.py            question bank to video
    ├── video_engine.py           drawing, measuring, voice and sync
    ├── palette.py                all slide colours from one brand colour
    ├── voices.py                 first names for voices
    └── make_audio.py             script-to-MP3 renderer
docs/                             images for this page
```

## Adding your own exam body

A profile is optional, but it saves research time for an exam body you return to. Copy `references/servicenow.md`, fill in the exam codes, the official sources, the logistics and the acronyms the voice gets wrong, and save it as `references/<exam-body>.md`. A look for the video is a small colour file in `assets/themes/`: no logos or copied icons. Pull requests with new profiles and looks are welcome.

## Disclaimer

This is an independent community project. It is not affiliated with, endorsed by or sponsored by Anthropic, Microsoft, ServiceNow or any exam body named here. Screens in the videos are simplified drawings made for teaching. Certification and product names are trademarks of their respective owners. `edge-tts` is a third-party library that uses Microsoft Edge's online read-aloud service; check that your use of the generated audio fits that service's terms.

## License

[MIT](LICENSE)
