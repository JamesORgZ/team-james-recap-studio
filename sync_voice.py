# -*- coding: utf-8 -*-
"""
TeamAlpha Recap Studio - Voice + SRT Sync Engine

စည်းမျဉ်း: အသံနဲ့ SRT ကို segments.json တစ်ခုတည်းကနေ ထုတ်တယ်။
segments = [{start: float, end: float, text: str, voice_file: str}, ...]

Sync နည်းလမ်း:
1. SRT cue တွေကို segment ရဲ့ start/end အတိအကျ နဲ့ ရေးတယ်။
2. အသံကို segment တစ်ခုချင်းစီ သူ့ start အချိန်နေရာမှာ အတိအကျ တင်တယ် (adelay)။
3. Segment အသံက သူ့ slot (end-start) ထက် ရှည်နေရင် atempo နဲ့ နည်းနည်း မြန်ပေးတယ်
   (အများဆုံး 1.30x; ဒီထက် ရှည်ရင် script စာသား ရှည်လွန်းတာ - warning ထုတ်တယ်)။
4. တိုနေရင် တိတ်ဆိတ်မှုနဲ့ slot အပြည့် ဖြည့်တယ် (apad + atrim)။
ဒါကြောင့် အသံ အစ/အဆုံး နဲ့ SRT cue အစ/အဆုံး အမြဲ တစ်ထပ်တည်း ကျတယ်။

CLI စမ်း:
  python sync_voice.py segments.json voice_full.wav recap.srt
"""
import json
import subprocess
import sys

MAX_ATEMPO = 1.30


def srt_time(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def make_srt(segments):
    lines = []
    for i, seg in enumerate(segments, 1):
        lines.append(str(i))
        lines.append(f"{srt_time(seg['start'])} --> {srt_time(seg['end'])}")
        lines.append(seg["text"].strip())
        lines.append("")
    return "\n".join(lines)


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path],
        capture_output=True, text=True)
    return float(out.stdout.strip())


def plan_atempo(file_dur, slot_dur):
    """လိုအပ်တဲ့ atempo factor (1.0 = မပြောင်း) နဲ့ warning ရှိမရှိ ပြန်ပေးတယ်။"""
    if file_dur <= slot_dur or slot_dur <= 0:
        return 1.0, False
    factor = file_dur / slot_dur
    return min(factor, MAX_ATEMPO), factor > MAX_ATEMPO


def build_voice_track(segments, out_wav):
    """segments တစ်ခုချင်းရဲ့ voice_file ကို start နေရာအတိအကျ မှာ တင် ဆက်တယ်။"""
    if not segments:
        raise ValueError("segments empty")
    cmd = ["ffmpeg", "-y"]
    for seg in segments:
        cmd += ["-i", seg["voice_file"]]
    fc = []
    warnings = []
    for i, seg in enumerate(segments):
        slot = seg["end"] - seg["start"]
        dur = probe_duration(seg["voice_file"])
        factor, warn = plan_atempo(dur, slot)
        if warn:
            warnings.append(
                f"segment {i + 1}: အသံ {dur:.1f}s, slot {slot:.1f}s - "
                f"script ရှည်လွန်းတယ်, 1.30x မြန်ထားပြီး ပိုတာ ဖြတ်မယ်")
        chain = f"[{i}:a]aresample=44100"
        if factor > 1.001:
            chain += f",atempo={factor:.3f}"
        chain += f",apad,atrim=0:{slot:.3f},adelay={int(seg['start'] * 1000)}:all=1[s{i}]"
        fc.append(chain)
    mix = "".join(f"[s{i}]" for i in range(len(segments)))
    total = max(s["end"] for s in segments)
    fc.append(f"{mix}amix=inputs={len(segments)}:normalize=0,"
              f"apad,atrim=0:{total:.3f}[aout]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[aout]",
            "-c:a", "pcm_s16le", out_wav]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed:\n" + r.stderr[-1200:])
    return warnings


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        return
    with open(sys.argv[1], encoding="utf-8") as f:
        segments = json.load(f)
    warns = build_voice_track(segments, sys.argv[2])
    with open(sys.argv[3], "w", encoding="utf-8") as f:
        f.write(make_srt(segments))
    print(f"OK: voice={sys.argv[2]}  srt={sys.argv[3]}  segments={len(segments)}")
    for w in warns:
        print("[WARN]", w)


if __name__ == "__main__":
    main()
