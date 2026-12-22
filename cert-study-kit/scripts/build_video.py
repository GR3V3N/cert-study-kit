#!/usr/bin/env python3
"""Question-walkthrough video from a question bank. Rules and file formats: references/video.md

Usage:  python3 build_video.py <work folder>/exam.json <command> [domain files]
  check [d1 d2 ...]  draw these domains (default: all), measure spacing, write contact sheets to look at
  sample             the first question only, as a short video, to approve look and voice
  encode             the full video: <CODE>-Question-Video-<Voice>.mp4
  sources            <CODE>-Question-Video-Sources.md with answers, links and video times (after encode)
Add --texts to print every text the kit itself writes or says, to translate into exam.json for another language.
KIT_VOICE=<name> overrides the voice in exam.json. Voice clips and picture clips are cached, so a rerun only redoes what changed.
"""
import glob, importlib, json, os, shutil, subprocess, sys

if len(sys.argv) < 3 or sys.argv[2] not in ("check", "sample", "encode", "sources"):
    sys.exit(__doc__)
os.environ["KIT_EXAM"] = os.path.abspath(sys.argv[1])
if not os.path.isfile(os.environ["KIT_EXAM"]): sys.exit(f"No such file: {sys.argv[1]}")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from video_engine import *
from video_engine import _dur
from voices import short_name

cmd = sys.argv[2]; sys.path.insert(0, WORK); sys.dont_write_bytecode = True
CODE, DOMS = EXAM["code"], EXAM["domains"]; files = [d["file"] for d in DOMS]
picked = [a for a in sys.argv[3:] if a != "--texts"] or files; whole = picked == files; total = sum(d["questions"] for d in DOMS)
if set(picked) - set(files): sys.exit(f"Not in exam.json: {', '.join(set(picked) - set(files))}")
SAY = dict(numbers=["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen"],
           welcome="Welcome to the question walkthrough for the {name} exam. It has {total} practice questions, spread over the exam domains by weight.",
           how="Each one works the same way. First a question. You get a short pause to pick an answer. Then the answer, and why the tempting wrong one is wrong. And then the idea behind it. The line at the bottom of the slide names the section to open in the sources document.",
           domain="Domain {n}. {name}. {weight} percent of the exam.", question="Question. ", answer="The answer is {letters}. ", answers="The answers are {letters}. ", joiner=" and ",
           bridges=["Here is the idea behind it. ", "Now the explanation. ", "Here is why, as a picture. ", "Let us look at how it works. "], end="That is the end of the walkthrough. Good luck with the exam.")
SAY.update(EXAM.get("spoken", {}))
TITLES = dict(title="{code} question walkthrough", tagline="Guess first, then the answer and why", facts="{name}  ·  {total} questions", note="Independent study material. Not made or endorsed by the exam body. Screens are simplified drawings.",
              how="How each question works", steps=[["1  The question", "A scenario with its options"], ["2  Your guess", "A short pause. Pick an answer before it appears"], ["3  The answer", "Which one is right, and why the tempting one is wrong"], ["4  The idea behind it", "A drawing or an example, built up step by step"]],
              end="End of the walkthrough", luck="Good luck with the exam")
TITLES.update(EXAM.get("titles", {}))
DOC = dict(title="{code} question video: answers and sources", intro="{total} questions for the {name} exam, with the answers, the reference pages behind them, and where each one is in `{file}` ({length}).",
           use="**From a slide to a source:** the line at the bottom of each answer and explanation slide names the domain and the numbered heading to open here. The links are under Sources.",
           overview="Overview", number="No.", concept="Concept", question="Question", answer="Answer", explanation="Explanation", weight="{weight} of the exam.",
           times="**In the video:** question {q}, answer {a}, explanation {e}. Bank question {n}.", trap="The trap", note="Note", sources="Sources", section="section")
DOC.update(EXAM.get("document", {}))
LANG = EXAM.get("lang", "en").split("-")[0].lower()
if "--texts" in sys.argv:   # everything the kit itself writes or says, ready to translate into exam.json
    print(json.dumps(dict(lang="xx", strings=TXT, titles=TITLES, spoken=SAY, document=DOC), ensure_ascii=False, indent=1)); sys.exit()


# ---------------------------------------------------------------- the bank is the only place where questions live
def bank():
    p = os.path.join(WORK, EXAM["bank"])
    if not shutil.which("node"): sys.exit("Node.js is needed to read the question bank")
    if not os.path.isfile(p): sys.exit(f"No question bank at {p}")
    r = subprocess.run(["node", os.path.join(HERE, "build_test.mjs"), p, "--json"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        r = subprocess.run(r.args[:-1], capture_output=True, text=True, encoding="utf-8"); sys.exit("The question bank could not be read. Fix its layout first (references/question-bank-format.md):\n" + (r.stdout + r.stderr).strip())
    return {q["n"]: q for q in json.loads(r.stdout)["questions"]}


BANK = bank(); USED = {}; PROBLEMS = []; NOTES = []
if LANG != "en":
    for part, all_keys in (("strings", TXT), ("titles", TITLES), ("spoken", SAY), ("document", DOC)):
        left = [k for k in all_keys if k not in EXAM.get(part, {})]
        if left: PROBLEMS.append(f"still in English, translate under \"{part}\" in exam.json: {', '.join(left)}")
    if VOICE.split("-")[0].lower() != LANG and "Multilingual" not in VOICE: PROBLEMS.append(f"the voice {VOICE} does not speak '{LANG}'; pick one with: edge-tts --list-voices")
beats = []; ROWS = []; NOW = ["intro"]


def question(c, dom):
    """Question, options and answer come from the bank by number. `scen` and `opts` may only shorten them for the slide."""
    q = dict(c["q"]); n = q["n"]
    if n not in BANK: sys.exit(f"{c['title']}: the bank has no question {n}")
    b = BANK[n]
    if n in USED: PROBLEMS.append(f"bank question {n} is used twice: {USED[n]} / {c['title']}")
    USED[n] = c["title"]
    if b["d"] != dom: PROBLEMS.append(f"bank question {n} belongs to '{b['d']}', not '{dom}'")
    for k, v in (("scen", b["q"]), ("opts", b["o"])):
        if k in q and q[k] != v: NOTES.append(f"bank question {n}: {k} is shortened for the slide")
        q.setdefault(k, v)
    if len(q["opts"]) != len(b["o"]): sys.exit(f"bank question {n}: the slide must keep all {len(b['o'])} options, in order")
    q["ans"] = b["a"]
    if q["trap"][0] in b["a"]: sys.exit(f"bank question {n}: the trap points at a correct option")
    return q


def add(slide, say=None, pause=0.0, tr="fade"):
    p = f"{FR}/b_{len(beats):04d}.png"; slide.save(p); PROBLEMS.extend(audit(slide, f"{len(beats):03d} {NOW[0]}"))
    beats.append(dict(say=speak(say) if say else None, pause=pause, png=p, tr=tr))


FR = os.path.join(WORK, "frames", "all" if whole else "_".join(picked)); os.makedirs(FR, exist_ok=True)
mods = {f: importlib.import_module(f).CONCEPTS for f in picked}
nb = sum(len(c["beats"]) + 5 for m in mods.values() for c in m) + len(mods) + 5
prog = lambda: min(1.0, len(beats) / nb)
fill = lambda t, **k: t.format(code=CODE, name=EXAM["name"], total=total, **k)
if whole:
    s = Slide("", 0.0, GUIDE); z = fit_text(s, fill(TITLES["title"]), W - 2 * MX, [96, 84, 72, 60], bold=True, display=True)
    s.text(fill(TITLES["title"]), MX, 420, z, INK, bold=True, display=True); s.text(TITLES["tagline"], MX, 520, fit_text(s, TITLES["tagline"], W - 2 * MX, [60, 50, 42], bold=True, display=True), ACC, bold=True, display=True)
    s.text(fill(TITLES["facts"]), MX, 610, fit_text(s, fill(TITLES["facts"]), W - 2 * MX, [34, 30, 26, 22]), MUTED); s.text(TITLES["note"], MX, 670, fit_text(s, TITLES["note"], W - 2 * MX, [26, 24, 22, 20]), MUTED); add(s, fill(SAY["welcome"]))
    s = Slide("", prog(), GUIDE); s.text(TITLES["how"], MX, 210, 68, INK, bold=True, display=True)
    for i, (a, b) in enumerate(TITLES["steps"]):
        y = 304 + i * 152; s.rrect(MX, y, W - 2 * MX, 128, 16, fill=CARD, stroke=LINE, lw=2); s.reg(MX, y, W - 2 * MX, 128, "card"); s.text(a, MX + 36, y + 76, 40, INK, bold=True); s.text(b, MX + 560, y + 74, fit_text(s, b, W - 2 * MX - 600, [32, 28, 24]), MUTED)
    add(s, fill(SAY["how"]), tr="slide")
for di, d in enumerate(DOMS):
    if d["file"] not in mods: continue
    C, dname, weight = mods[d["file"]], d["name"], f"{d['weight']:g}%"; cn = sum(x["questions"] for x in DOMS[:di])
    if len(C) != d["questions"]: (PROBLEMS if whole else NOTES).append(f"{d['file']}: {len(C)} questions, exam.json says {d['questions']}")
    add(section_card(di + 1, len(DOMS), dname, weight, d["questions"], prog()), fill(SAY["domain"].replace("{name}", dname), n=SAY["numbers"][di + 1], weight=f"{d['weight']:g}"), pause=0.4, tr="smoothleft")
    part = f"{TXT['domain'].format(n=di + 1, total=len(DOMS))}  ·  {dname}"; rows = []
    for c in C:
        cn += 1; NOW[0] = f"[{cn}] {c['title'][:28]}"; q = question(c, dname); A = q["ans"]; g = G(); c["draw"](g); g.fit(); PROBLEMS += lint(g, f"[{cn}] {c['title'][:28]}")
        if max(e[2] for e in g.el) > len(c["beats"]) or [b[1] for b in c["beats"]] != list(range(1, len(c["beats"]) + 1)): PROBLEMS.append(f"[{cn}] steps of the beats and the drawing do not match")
        where = (TXT["domain_long"].format(n=di + 1, name=dname), f"{cn}. {c['title']}"); num = TXT["number"].format(n=cn, total=total); b0 = len(beats)
        add(question_slide(part, prog(), q, 0, num), SAY["question"] + (q.get("say") or q["scen"]), tr="slide")
        add(question_slide(part, prog(), q, 1, num), q.get("opts_say") or " ".join(f"{'ABCDEFGH'[i]}. {o.rstrip('.')}." for i, o in enumerate(q["opts"])))
        add(question_slide(part, prog(), q, 2, num), None, pause=float(EXAM.get("pause", 4)))
        letters = SAY["joiner"].join("ABCDEFGH"[i] for i in A)
        sl = question_slide(part, prog(), q, 3, num); source_line(sl, *where); add(sl, (SAY["answer"] if len(A) == 1 else SAY["answers"]).format(letters=letters) + q["why"])
        sl = question_slide(part, prog(), q, 4, num); source_line(sl, *where); add(sl, q["trap"][1], pause=0.3)
        for bi, (say, step, cap) in enumerate(c["beats"]):
            s = base(part, prog(), c["title"], TXT["concept"].format(n=cn, total=total)); draw_diagram(s, g, step); caption(s, cap); source_line(s, *where)
            add(s, (SAY["bridges"][cn % len(SAY["bridges"])] if bi == 0 else "") + say, tr="slide" if bi == 0 else "fade")
        L = [len(o) for o in q["opts"]]
        for r in c["refs"]:
            if len(r) != 3 or not r[2].startswith("https://"): PROBLEMS.append(f"[{cn}] source must be (page title, section, https link): {r}")
        if not c["refs"]: PROBLEMS.append(f"[{cn}] no source")
        rows.append(dict(n=cn, bank=q["n"], title=c["title"], scen=q["scen"], opts=q["opts"], ans=A, why=q["why_cap"], trap=q["trap"][2], refs=c["refs"], note=c.get("note", ""), b=(b0, b0 + 3, b0 + 5), rank=[sorted(L, reverse=True).index(L[i]) + 1 for i in A], even=max(L) <= 1.4 * min(L)))
        if cmd == "sample": break
    ROWS.append(dict(n=di + 1, name=dname, weight=weight, rows=rows))
    if cmd == "sample": break
if whole and cmd != "sample":
    s = Slide("", 1.0, GUIDE); s.rect(0, 0, W, H - 10, K["header"]); s.text(TITLES["end"], MX, 500, fit_text(s, TITLES["end"], W - 2 * MX, [96, 80, 64], bold=True, display=True), WHITE, bold=True, display=True); s.text(TITLES["luck"], MX, 590, 40, FAINT)
    add(s, SAY["end"], pause=1.0, tr="smoothleft")

allq = [r for d in ROWS for r in d["rows"]]; one = [r for r in allq if len(r["ans"]) == 1]
if len(one) >= 8:
    longest = [r["n"] for r in one if r["rank"][0] == 1]
    if len(longest) > 0.35 * len(one): NOTES.append(f"the correct option is the longest in {len(longest)} of {len(one)}: {longest}")
    for i in range(4):
        k = sum(r["ans"][0] == i for r in one)
        if k > 0.4 * len(one): NOTES.append(f"the answer is {'ABCD'[i]} in {k} of {len(one)}")
if [r for r in allq if not r["even"]]: NOTES.append(f"options of uneven length in: {[r['n'] for r in allq if not r['even']]}")
words = sum(spoken_words(b["say"]) for b in beats if b["say"])
print(f"{len(allq)} questions, {len(beats)} slide states, about {words / 160 + len(allq) * 0.1:.0f} minutes. Brand colour: {THEME.get('brand', 'none, neutral look')}. Voice: {short_name(VOICE)}")
if not EXAM.get("theme"): NOTES.append('no colour chosen for this exam, so the look is neutral. Add "theme": {"brand": "#RRGGBB"}, or "theme": "neutral" if that is meant')
if missing_letters(): PROBLEMS.append(f"no installed font has these letters, so they show as boxes: {missing_letters()}  Install a font for this script, such as Noto Sans")
print(f"PROBLEMS: {len(PROBLEMS)}", *("  " + p for p in dict.fromkeys(PROBLEMS)), sep="\n"); print(*(f"NOTE: {n}" for n in NOTES), sep="\n")

if cmd == "check":
    d = os.path.join(WORK, "sheets"); os.makedirs(d, exist_ok=True); tag = "all" if whole else "_".join(picked)
    for f in glob.glob(f"{d}/{tag}_*.png"): os.remove(f)
    show = [b["png"] for b in beats if b["say"]]
    for k in range(0, len(show), 6):
        sheet = cairo.ImageSurface(cairo.FORMAT_RGB24, 1920, 1620); c = cairo.Context(sheet)
        for j, p in enumerate(show[k:k + 6]):
            c.save(); c.translate((j % 2) * 960, (j // 2) * 540); c.scale(0.5, 0.5); c.set_source_surface(cairo.ImageSurface.create_from_png(p)); c.get_source().set_filter(cairo.FILTER_BEST); c.paint(); c.restore()
        sheet.write_to_png(f"{d}/{tag}_{k // 6:02d}.png")
    print(f"Look at every sheet: {d}/{tag}_00.png and on, {(len(show) + 5) // 6} in all")
    sys.exit(1 if PROBLEMS else 0)
if PROBLEMS: sys.exit("Fix the problems first; nothing was rendered.")
OUT = os.path.join(WORK, f"{CODE}-Question-Video-{short_name(VOICE)}.mp4")
if cmd == "sample": assemble(beats, os.path.join(WORK, f"{CODE}-Sample-{short_name(VOICE)}.mp4"), os.path.join(WORK, "clips"))
if cmd == "encode":
    if not whole: sys.exit("encode renders all domains; use check for single ones")
    assemble(beats, OUT, os.path.join(WORK, "clips"))
if cmd == "sources":
    miss = sum(1 for b in beats if b["say"] and not os.path.exists(tts_path(b["say"])))
    if miss: sys.exit(f"{miss} voice clips are missing or out of date: run encode with this voice first, so the times are right")
    t = 0.0; ts = []; mm = lambda x: f"{int(x // 60)}:{int(x % 60):02d}"
    for b in beats: ts.append(t); t += (_dur(tts_path(b["say"])) + 0.28 if b["say"] else 0) + (b["pause"] or 0)
    L = "ABCDEFGH"; D = DOC; o = ["# " + D["title"].format(code=CODE), "", D["intro"].format(total=len(allq), name=EXAM["name"], file=os.path.basename(OUT), length=mm(t)), "", D["use"], "", TITLES["note"], "", f"## {D['overview']}", "",
        f"| {D['number']} | {D['concept']} | {D['question']} | {D['answer']} | {D['explanation']} |", "|---|---|---|---|---|"]
    o += [f"| {r['n']} | {r['title'].replace('|', '/')} | " + " | ".join(mm(ts[i]) for i in r["b"]) + " |" for r in allq]
    for d in ROWS:
        o += ["", f"## {TXT['domain_long'].format(n=d['n'], name=d['name'])}", "", D["weight"].format(weight=d["weight"])]
        for r in d["rows"]:
            q_, a_, e_ = (mm(ts[i]) for i in r["b"])
            o += ["", f"### {r['n']}. {r['title']}", "", D["times"].format(q=q_, a=a_, e=e_, n=r["bank"]), "", r["scen"], ""] + [f"- **{L[i]}.** {x}" for i, x in enumerate(r["opts"])]
            o += ["", f"**{D['answer']}: {SAY['joiner'].join(L[i] for i in r['ans'])}.** {r['why']}", "", f"**{D['trap']}:** {r['trap']}"] + (["", f"**{D['note']}:** {r['note']}"] if r["note"] else []) + ["", f"**{D['sources']}**", ""] + [f"- [{p}]({u})" + (f", {D['section']}: {sec}" if sec else "") for p, sec, u in r["refs"]]
    f = os.path.join(WORK, f"{CODE}-Question-Video-Sources.md"); open(f, "w", encoding="utf-8").write("\n".join(o) + "\n"); print("WROTE", f)
