#!/usr/bin/env python3
"""Render a narration script to one MP3 with edge-tts.

Usage:  TTS_VOICE=<first name or full voice name> python3 make_audio.py script.txt out.mp3 [seconds budget]

Splits on "Part <n>." boundaries and ~450-word chunks, renders three chunks at a
time with retries, checks each chunk's duration against its length, and joins
the chunks losslessly with ffmpeg. Resumable: rerun the same command until it
prints DONE. Needs: pip install edge-tts, plus ffmpeg/ffprobe on PATH.

Other languages: a line that holds only "Part <n>." marks where a part starts and is
not read aloud, so the translated title below it is the first thing the listener hears.
"""
import asyncio, os, sys, time, subprocess, re
import edge_tts
from voices import full_name

SRC, OUTMP3 = sys.argv[1], sys.argv[2]
budget = float(sys.argv[3]) if len(sys.argv) > 3 else 1500
CH = OUTMP3 + ".chunks"
VOICE, RATE, MAXW = full_name(os.environ.get("TTS_VOICE", "andrew")), "+4%", 450
start = time.time()
os.makedirs(CH, exist_ok=True)

def words(t):
    """Length in words, also for scripts that do not put spaces between words (Japanese, Chinese, Thai ...)."""
    han, thai = r"[\u3040-\u30ff\u3400-\u9fff]", r"[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff]"
    return len(re.sub(f"{han}|{thai}", " ", t).split()) + len(re.findall(han, t)) // 2 + len(re.findall(thai, t)) // 5

MARK = re.compile(r"^Part [A-Za-z-]+\.[ \t]*(?:\n|$)")
paras = [p.strip() for p in open(SRC, encoding="utf-8").read().split("\n\n") if p.strip()]
segs, cur, curw = [], [], 0
for p in paras:
    newpart = bool(re.match(r"^Part [A-Za-z-]+\.", p)); p = MARK.sub("", p).strip(); w = words(p)
    if cur and (newpart or curw + w > MAXW):
        segs.append("\n\n".join(cur)); cur, curw = [], 0
    if p:
        cur.append(p); curw += w
if cur:
    segs.append("\n\n".join(cur))

def dur(f):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip())
    except Exception:
        return 0.0

def ok(i):
    f = f"{CH}/seg_{i:03d}.mp3"
    return os.path.exists(f) and dur(f) >= words(segs[i]) / 3.0 * 0.7

async def gen(i):
    f = f"{CH}/seg_{i:03d}.mp3"
    for n in range(5):
        try:
            await asyncio.wait_for(edge_tts.Communicate(segs[i], VOICE, rate=RATE).save(f), 200)
            if ok(i):
                return True
        except Exception as e:
            print("retry", i, type(e).__name__, flush=True); await asyncio.sleep(2 + 3 * n)
    return False

async def main():
    todo = [i for i in range(len(segs)) if not ok(i)]
    print(f"{len(segs)} segments, {len(todo)} to do", flush=True)
    while todo and time.time() - start < budget:
        batch, todo = todo[:3], todo[3:]
        await asyncio.gather(*(gen(i) for i in batch))
    left = [i for i in range(len(segs)) if not ok(i)]
    if left:
        print("REMAINING", left); return
    with open(f"{CH}/list.txt", "w") as fl:
        for i in range(len(segs)):
            fl.write(f"file '{os.path.abspath(CH)}/seg_{i:03d}.mp3'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", f"{CH}/list.txt", "-c", "copy", OUTMP3])
    d = dur(OUTMP3)
    print(f"DONE {OUTMP3} {int(d // 60)}m{int(d % 60)}s")

asyncio.run(main())
