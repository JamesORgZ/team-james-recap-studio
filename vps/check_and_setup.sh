#!/usr/bin/env bash
# TeamAlpha Recap Studio - VPS check + setup (Ubuntu 24.04)
# Run as root:  bash check_and_setup.sh
# Safe to re-run. It CHECKS first, installs only what is missing,
# and proves the editor works by rendering a 5-second test video.
set -u

echo "============================================================"
echo " Recap Studio VPS Check + Setup"
echo "============================================================"

# --- Fail early: must be root + Ubuntu ---
if [ "$(id -u)" != "0" ]; then
  echo "[FAIL] Run as root (you are not root)."
  exit 1
fi
. /etc/os-release 2>/dev/null || { echo "[FAIL] Cannot read /etc/os-release"; exit 1; }
echo "OS: $PRETTY_NAME"
case "$ID" in
  ubuntu) : ;;
  *) echo "[WARN] This script was written for Ubuntu. Continuing anyway." ;;
esac

# --- Spec report ---
echo
echo "--- Your VPS spec ---"
echo "CPU cores : $(nproc)"
free -h | awk 'NR==2{print "RAM total : "$2"  (free: "$4")"}'
df -h / | awk 'NR==2{print "Disk /    : "$2"  (free: "$4")"}'
if command -v nvidia-smi >/dev/null 2>&1; then
  echo "GPU       : $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null)"
else
  echo "GPU       : NONE (CPU only) - VoxCPM2 voice clone stays on the local PC."
  echo "            Whisper will run on CPU (small model), editor renders on CPU."
fi

# --- Install base tools (only if missing) ---
echo
echo "--- Installing base tools ---"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip ffmpeg aria2 git unzip curl fontconfig >/dev/null
echo "[OK] python3 / ffmpeg / aria2 installed"
python3 --version
ffmpeg -version 2>/dev/null | head -1

# --- App folder + venv ---
APP=/opt/recap-studio
mkdir -p "$APP" "$APP/outputs" "$APP/fonts"
if [ ! -x "$APP/.venv/bin/python" ]; then
  python3 -m venv "$APP/.venv"
fi
"$APP/.venv/bin/pip" install -q --upgrade pip
"$APP/.venv/bin/pip" install -q yt-dlp gradio
echo "[OK] venv ready at $APP/.venv (yt-dlp + gradio)"

# --- Copy editor files if they sit next to this script ---
HERE="$(cd "$(dirname "$0")" && pwd)"
for f in editor_core.py app.py; do
  [ -f "$HERE/$f" ] && cp "$HERE/$f" "$APP/" && echo "[OK] copied $f"
done
[ -f "$HERE/fonts/NotoSansMyanmar-Bold.ttf" ] && cp "$HERE/fonts/NotoSansMyanmar-Bold.ttf" "$APP/fonts/"

# --- Proof test: render a 5s vertical video with blur + logo ---
echo
echo "--- Proof test: rendering 5s sample ---"
cd "$APP"
ffmpeg -y -v error -f lavfi -i testsrc2=duration=5:size=1280x720:rate=30 \
  -f lavfi -i sine=frequency=440:duration=5 -c:v libx264 -c:a aac -shortest sample_in.mp4
if [ -f editor_core.py ]; then
  "$APP/.venv/bin/python" editor_core.py sample_in.mp4 outputs/vps_test_out.mp4 \
    --ratio 9:16 --zoom 120 --blur-bottom 0.82 --filter cinematic
  if [ -f outputs/vps_test_out.mp4 ]; then
    echo "[SUCCESS] outputs/vps_test_out.mp4 rendered on this VPS."
    ffprobe -v error -show_entries stream=width,height -of csv outputs/vps_test_out.mp4 | head -2
  else
    echo "[FAIL] Render produced no file - send a screenshot of this window to Pip."
    exit 1
  fi
else
  echo "[WARN] editor_core.py not found next to this script - skipped render test."
  echo "       Upload editor_core.py + app.py + fonts/ into $APP and re-run."
fi

echo
echo "============================================================"
echo " DONE. Next (later): put the Telegram bot + pipeline here,"
echo " voice clone step stays on the local PC (GPU)."
echo "============================================================"
