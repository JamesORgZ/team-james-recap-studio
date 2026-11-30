# -*- coding: utf-8 -*-
"""
Recap Studio - tools bootstrap
ffmpeg/ffprobe PATH မှာ မရှိရင် static build ကို တစ်ခါ download ဆွဲပြီး
tools/bin ထဲ ထည့်တယ် (နောက်ပိုင်း အဲဒီကပဲ သုံးတယ်)။ yt-dlp အတွက် venv
Scripts folder ကိုလည်း PATH ထဲ ထည့်ပေးတယ်။ ရှိပြီးသားဆိုရင် ဘာမှ မလုပ်ဘူး။
"""
import io
import os
import shutil
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
BIN_DIR = os.path.join(HERE, "tools", "bin")
FFMPEG_ZIP = ("https://github.com/BtbN/ffmpeg-builds/releases/download/"
              "latest/ffmpeg-master-latest-win64-gpl.zip")
_done = False


def _prepend_path(p):
    if p and os.path.isdir(p) and p not in os.environ.get("PATH", ""):
        os.environ["PATH"] = p + os.pathsep + os.environ.get("PATH", "")


def ensure_tools():
    global _done
    if _done:
        return True
    _done = True
    # venv Scripts (yt-dlp စသည် ရအောင်)
    _prepend_path(os.path.dirname(sys.executable))
    _prepend_path(BIN_DIR)
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return True
    # bundled ရှိပြီးသားလား
    if os.path.isfile(os.path.join(BIN_DIR, "ffmpeg.exe")):
        _prepend_path(BIN_DIR)
        return bool(shutil.which("ffmpeg"))
    if sys.platform != "win32":
        print("[tools] ffmpeg not found (non-Windows) - install it manually")
        return False
    try:
        print("[tools] ffmpeg not found - downloading static build once (~90MB)...")
        req = urllib.request.Request(FFMPEG_ZIP, headers={"User-Agent": "RecapStudio"})
        with urllib.request.urlopen(req, timeout=300) as r:
            data = r.read()
        zf = zipfile.ZipFile(io.BytesIO(data))
        os.makedirs(BIN_DIR, exist_ok=True)
        for name in zf.namelist():
            base = os.path.basename(name)
            if base in ("ffmpeg.exe", "ffprobe.exe"):
                with zf.open(name) as src, open(os.path.join(BIN_DIR, base), "wb") as out:
                    shutil.copyfileobj(src, out)
        _prepend_path(BIN_DIR)
        ok = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
        print("[tools] ffmpeg ready" if ok else "[tools] ffmpeg download failed")
        return ok
    except Exception as e:
        print(f"[tools] ffmpeg download failed: {e}")
        return False
