# -*- coding: utf-8 -*-
"""
Recap Studio - PC side worker (Windows, skeleton)
Run:  python pc_worker.py
Env (set in .env next to this file, or as environment variables):
  VPS_URL     = http://<vps-ip>:8790
  RECAP_TOKEN = VPS နဲ့ တူညီတဲ့ token
အလုပ်: 30s တစ်ခါ VPS ကို poll -> voice_wait job ရှိရင် script segments ယူ
      -> VoxCPM2 နဲ့ အသံထုတ် (generate_voice ထဲမှာ dashboard engine ချိတ်ရန်)
      -> voice.wav ပြန်တင်
PC ပိတ်ထားရင် job တွေ VPS မှာ စောင့်နေမယ် - ပျောက်မသွားဘူး။
"""
import io
import json
import os
import time
import wave

import requests

VPS_URL = os.environ.get("VPS_URL", "http://127.0.0.1:8790").rstrip("/")
TOKEN = os.environ.get("RECAP_TOKEN", "")
POLL_SEC = 30
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "voice_work")
os.makedirs(WORK, exist_ok=True)

HEADERS = {"x-token": TOKEN}


def generate_voice(segments, out_wav):
    """TODO (အပြည့် ချိတ်ရန်): VoxCPM2 dashboard engine ကို ဒီမှာ ခေါ်ရမယ်။
    segments: [{start, end, text}, ...] — အပိုင်းလိုက် ထုတ်ပြီး
    start အချိန်အတိုင်း တိတ်ဆိတ်မှု ထည့်ဆက်ကာ out_wav တစ်ခုတည်း ဖြစ်အောင် လုပ်ရမယ်။
    အခု skeleton မှာ segments အရေအတွက်ကို စစ်ပြီး placeholder တိတ်ဆိတ်ဖိုင် ထုတ်ပေးတယ်
    (pipeline ချိတ်ဆက်မှု စမ်းရန် အတွက်ပဲ — အသံ အစစ် မဟုတ်သေး)။
    """
    total = max((s.get("end", 0) for s in segments), default=5)
    sr = 24000
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b"\x00\x00" * int(sr * max(total, 1)))
    print(f"  [skeleton] {len(segments)} segments, {total:.1f}s placeholder voice")


def main():
    if not TOKEN:
        print("[FAIL] RECAP_TOKEN not set - see HYBRID_MM.md")
        return
    print(f"Recap Studio PC worker started. Polling {VPS_URL} every {POLL_SEC}s ...")
    while True:
        try:
            r = requests.get(f"{VPS_URL}/jobs/next-voice", headers=HEADERS, timeout=15)
            r.raise_for_status()
            job = r.json().get("job")
            if job:
                jid = job["id"]
                print(f"Job {jid}: {job.get('title', '')} - {len(job['segments'])} segments")
                out_wav = os.path.join(WORK, f"{jid}.wav")
                generate_voice(job["segments"], out_wav)
                with open(out_wav, "rb") as f:
                    up = requests.post(f"{VPS_URL}/jobs/{jid}/voice",
                                       headers=HEADERS,
                                       files={"file": ("voice.wav", f, "audio/wav")},
                                       timeout=300)
                up.raise_for_status()
                print(f"Job {jid}: voice uploaded OK")
            else:
                print(".", end="", flush=True)
        except Exception as e:
            print(f"\n[WARN] poll failed: {e}")
        time.sleep(POLL_SEC)


if __name__ == "__main__":
    main()
