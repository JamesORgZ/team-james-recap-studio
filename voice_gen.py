# -*- coding: utf-8 -*-
"""
Recap Studio - Voice step (Studio ဘက်က ခေါ်တယ်)
segments.json -> vox_worker (VoxCPM2) -> segment wav တွေ -> sync_voice ဆက်
-> voice_full.wav + recap.srt (အချိန် တစ်ထပ်တည်း)

Worker Python ရွေးနည်း:
  1) .env ထဲမှာ VOX_WORKER_PYTHON=<python.exe လမ်းကြောင်း>
     (ဥပမာ VoxCPM2 dashboard ရဲ့ dashboard-env\\Scripts\\python.exe)
  2) မရှိရင် လက်ရှိ Python မှာ voxcpm import လို့ ရလား စမ်းတယ်
နှစ်ခုလုံး မရရင် ဘာလုပ်ရမလဲ အတိအကျ ပြောပြီး ရပ်တယ်။
VOX_WORKER_SCRIPT env နဲ့ worker script ကို လဲ သတ်မှတ်နိုင်တယ် (စမ်းသပ်ရန်)။
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sync_voice  # noqa: E402


def _worker_python():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    p = (os.environ.get("VOX_WORKER_PYTHON") or "").strip()
    if p and os.path.isfile(p):
        return p
    try:
        import voxcpm  # noqa: F401
        return sys.executable
    except Exception:
        return None


def make_voice(segments, work_dir, voices_dir=None, progress_cb=None):
    """segments (voice_file မပါသေး) -> (voice_full.wav, recap.srt, warnings)"""
    voices_dir = voices_dir or os.path.join(HERE, "voices")
    seg_dir = os.path.join(work_dir, "seg_wavs")
    os.makedirs(seg_dir, exist_ok=True)

    py = _worker_python()
    if not py:
        raise RuntimeError(
            "VoxCPM2 worker Python မတွေ့ပါ။ လုပ်ရန်: Studio folder ထဲက .env ဖိုင်မှာ "
            "VOX_WORKER_PYTHON= ကို VoxCPM2 dashboard ရဲ့ venv python လမ်းကြောင်း ထည့်ပါ "
            "(ဥပမာ C:\\Users\\James\\Downloads\\voxcpm2-local-dashboard\\dashboard-env\\Scripts\\python.exe) "
            "သို့မဟုတ် studio-env ထဲမှာ voxcpm သွင်းပါ။")
    worker = os.environ.get("VOX_WORKER_SCRIPT") or os.path.join(HERE, "vox_worker.py")
    seg_json = os.path.join(work_dir, "segments.json")
    with open(seg_json, "w", encoding="utf-8") as f:
        json.dump(segments, f, ensure_ascii=False, indent=2)
    print(f"[voice] worker python: {py}")
    proc = subprocess.Popen([py, worker, seg_json, voices_dir, seg_dir],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")
    tail = []
    for line in proc.stdout:
        tail.append(line)
        tail = tail[-40:]
        line = line.strip()
        if line.startswith("PROGRESS ") and progress_cb:
            try:
                done, total = line.split()[1].split("/")
                progress_cb(int(done), int(total))
            except Exception:
                pass
    proc.wait()
    print("".join(tail)[-3000:])
    if proc.returncode != 0:
        raise RuntimeError("VoxCPM2 worker မအောင်မြင်ပါ:\n" + "".join(tail)[-1200:])

    for i, seg in enumerate(segments):
        seg["voice_file"] = os.path.join(seg_dir, f"seg_{i:03d}.wav")
        if not os.path.isfile(seg["voice_file"]):
            raise RuntimeError(f"segment {i + 1} ရဲ့ အသံဖိုင် မထွက်လာပါ")
    voice_wav = os.path.join(work_dir, "voice_full.wav")
    warnings = sync_voice.build_voice_track(segments, voice_wav)
    srt_path = os.path.join(work_dir, "recap.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(sync_voice.make_srt(segments))
    return voice_wav, srt_path, warnings
