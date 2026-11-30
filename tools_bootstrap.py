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


def ensure_whisper_gpu():
    """Whisper GPU အတွက် nvidia-cublas/cudnn pip package တွေ မရှိရင် တစ်ခါ သွင်းတယ်။
    မအောင်မြင်ရင်/ကြာရင် ပြဿနာ မရှိဘူး - pipeline က CPU နဲ့ အလိုအလျောက် လုပ်တယ်။"""
    marker = os.path.join(HERE, "tools", ".whisper_gpu_done")
    try:
        import nvidia.cublas  # noqa: F401
        import nvidia.cudnn  # noqa: F401
        if not os.path.isfile(marker):
            os.makedirs(os.path.dirname(marker), exist_ok=True)
            open(marker, "w").close()
        return True
    except Exception:
        # marker အဟောင်း ရှိပြီး import မရရင် marker ကို မယုံဘူး - ဖျက်ပြီး ပြန် သွင်းမယ်
        if os.path.isfile(marker):
            try:
                os.remove(marker)
            except Exception:
                pass
            print("[tools] stale GPU marker found but libraries missing - reinstalling")
    if sys.platform != "win32":
        return False
    try:
        print("[tools] Installing Whisper GPU libraries once (nvidia-cublas + cudnn, ~1GB)...")
        import subprocess
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q",
                            "nvidia-cublas-cu12", "nvidia-cudnn-cu12"],
                           capture_output=True, text=True, timeout=1200)
        if r.returncode == 0:
            os.makedirs(os.path.dirname(marker), exist_ok=True)
            open(marker, "w").close()
            print("[tools] Whisper GPU libraries installed - "
                  "restart Studio so Whisper uses GPU (cuda)")
        else:
            # marker မရေးဘူး - နောက် start မှာ ပြန် စမ်းမယ်
            print("[tools] Whisper GPU install failed - will retry next start; "
                  "CPU mode for now")
        return r.returncode == 0
    except Exception as e:
        print(f"[tools] Whisper GPU install skipped: {e}")
        return False


def ensure_voxcpm_latest():
    """Worker env (.env VOX_WORKER_PYTHON) ထဲက voxcpm package ကို နောက်ဆုံး
    version သို့ တစ်ခါ upgrade လုပ်တယ်။ Model က openbmb/VoxCPM2 (နောက်ဆုံး major
    release) ကို from_pretrained က auto pull လုပ်တယ်။"""
    marker = os.path.join(HERE, "tools", ".voxcpm_upgraded")
    if os.path.isfile(marker):
        return True
    py = None
    env_path = os.path.join(HERE, ".env")
    if os.path.isfile(env_path):
        for line in open(env_path, encoding="utf-8", errors="replace"):
            line = line.strip()
            if line.startswith("VOX_WORKER_PYTHON="):
                py = line.split("=", 1)[1].strip().strip('"').strip("'")
                break
    if not py or not os.path.isfile(py):
        return False  # .env မပြင်ရသေးရင် နောက်မှ ပြန် စမ်းမယ် (marker မရေးဘူး)
    try:
        print("[tools] Upgrading voxcpm package to latest in worker env (one-time)...")
        import subprocess
        r = subprocess.run([py, "-m", "pip", "install", "-q", "-U", "voxcpm"],
                           capture_output=True, text=True, timeout=1200)
        os.makedirs(os.path.dirname(marker), exist_ok=True)
        open(marker, "w").close()
        print("[tools] voxcpm upgrade done" if r.returncode == 0 else
              "[tools] voxcpm upgrade failed - keeping current version")
        return r.returncode == 0
    except Exception as e:
        print(f"[tools] voxcpm upgrade skipped: {e}")
        return False
