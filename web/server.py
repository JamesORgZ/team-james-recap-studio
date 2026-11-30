# -*- coding: utf-8 -*-
"""
Team James Recap Studio - Web Editor server (stdlib ပဲ, အပို package မလို)
run_studio.bat က ဒါကို ခေါ်တယ် -> http://127.0.0.1:7861
API: load/upload video, Gemini script, VoxCPM2 voice, WYSIWYG export.
"""
import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
WORK = os.path.join(ROOT, "work", "job_web")
OUT = os.path.join(ROOT, "outputs")
os.makedirs(WORK, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

STATE = {"source": None, "voice": None, "srt": None, "music": None, "segments": [],
         "progress": {"pct": 0, "msg": ""}}


def set_progress(pct, msg):
    STATE["progress"] = {"pct": int(pct), "msg": msg}

import studio_core  # noqa: E402
import wysiwyg_render  # noqa: E402


def _duration(path):
    return studio_core.probe_duration(path) if path else 0


def _media_url(path):
    # /stream/ + extension-less URL: IDM လို download manager တွေက .mp4 URL ကို
    # လုယူ download လုပ်တတ်လို့ browser ကို တိုက်ရိုက် play ခိုင်းတဲ့ ပုံစံ
    rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    return "/stream/" + rel


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n).decode("utf-8") or "{}")

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/api/progress":
            return self._json(STATE["progress"])
        if u.path == "/":
            p = os.path.join(HERE, "index.html")
            data = open(p, "rb").read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if u.path.startswith("/stickers/"):
            name = os.path.basename(u.path).replace(".png", "")
            paths = studio_core.make_stickers()
            p = paths.get(name)
            if p and os.path.isfile(p):
                return self._serve_file(p)
            return self._json({"error": "sticker not found"}, 404)
        if u.path.startswith("/media/") or u.path.startswith("/stream/"):
            rel = u.path.split("/", 2)[2]
            p = os.path.normpath(os.path.join(ROOT, rel))
            if p.startswith(ROOT) and os.path.isfile(p):
                return self._serve_file(p)
            return self._json({"error": "file not found"}, 404)
        self._json({"error": "not found"}, 404)

    def _serve_file(self, path):
        size = os.path.getsize(path)
        rng = self.headers.get("Range")
        ctype = ("video/mp4" if path.endswith(".mp4") else
                 "audio/wav" if path.endswith(".wav") else
                 "image/png" if path.endswith(".png") else
                 "application/octet-stream")
        if rng and rng.startswith("bytes="):
            try:
                a, b = rng[6:].split("-", 1)
                start = int(a) if a else 0
                end = int(b) if b else size - 1
            except Exception:
                start, end = 0, size - 1
            end = min(end, size - 1)
            self.send_response(206)
            self.send_header("Content-Disposition", "inline")
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            with open(path, "rb") as f:
                f.seek(start)
                self.wfile.write(f.read(end - start + 1))
            return
        self.send_response(200)
        self.send_header("Content-Disposition", "inline")
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(size))
        self.end_headers()
        with open(path, "rb") as f:
            while True:
                chunk = f.read(262144)
                if not chunk:
                    break
                self.wfile.write(chunk)

    def do_POST(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/api/upload":
                name = (q.get("name", ["video.mp4"])[0])
                ext = os.path.splitext(name)[1] or ".mp4"
                dest = os.path.join(WORK, "source" + ext)
                n = int(self.headers.get("Content-Length", 0))
                with open(dest, "wb") as f:
                    left = n
                    while left > 0:
                        chunk = self.rfile.read(min(262144, left))
                        if not chunk:
                            break
                        f.write(chunk)
                        left -= len(chunk)
                STATE.update(source=dest, voice=None, srt=None, segments=[])
                return self._json({"ok": True, "video": _media_url(dest),
                                   "duration": _duration(dest)})
            if u.path == "/api/music":
                name = (q.get("name", ["music.mp3"])[0])
                ext = os.path.splitext(name)[1] or ".mp3"
                dest = os.path.join(WORK, "music" + ext)
                n = int(self.headers.get("Content-Length", 0))
                with open(dest, "wb") as f:
                    left = n
                    while left > 0:
                        chunk = self.rfile.read(min(262144, left))
                        if not chunk:
                            break
                        f.write(chunk)
                        left -= len(chunk)
                STATE["music"] = dest
                return self._json({"ok": True})
            if u.path == "/api/load":
                import pipeline
                data = self._read_json()
                src = pipeline.step_download(data.get("url", ""), WORK)
                STATE.update(source=src, voice=None, srt=None, segments=[])
                return self._json({"ok": True, "video": _media_url(src),
                                   "duration": _duration(src)})
            if u.path == "/api/script":
                import pipeline
                data = self._read_json()
                if not STATE["source"]:
                    return self._json({"error": "video အရင် load လုပ်ပါ"}, 400)
                set_progress(1, "Whisper စတင်နေတယ်...")
                tsegs = pipeline.step_transcribe(
                    STATE["source"],
                    progress_cb=lambda p, m: set_progress(int(p * 0.85), m))
                set_progress(88, "Gemini script ရေးနေတယ် (key rotation)...")
                segs, warns = pipeline.step_script(
                    tsegs, data.get("mode", "real_recap"),
                    progress_cb=lambda d, t: set_progress(
                        88 + int(d / max(t, 1) * 11),
                        f"Gemini script ရေးနေတယ်: အပိုင်း {d}/{t}"))
                STATE["segments"] = segs
                set_progress(100, "Script ရပြီ ✅")
                return self._json({"ok": True, "segments": segs, "warnings": warns})
            if u.path == "/api/voice":
                import voice_gen
                data = self._read_json()
                segs = data.get("segments") or STATE["segments"]
                if not segs:
                    return self._json({"error": "script အရင် ထုတ်ပါ"}, 400)
                STATE["segments"] = segs
                set_progress(1, "အသံ စထုတ်နေတယ် (VoxCPM2 model load)...")
                vw, srt, warns = voice_gen.make_voice(
                    segs, WORK,
                    progress_cb=lambda d, t: set_progress(
                        int(d / max(t, 1) * 95), f"အသံ ထုတ်နေတယ်: segment {d}/{t}"))
                STATE.update(voice=vw, srt=srt)
                set_progress(100, "အသံ ရပြီ ✅")
                return self._json({"ok": True, "audio": _media_url(vw),
                                   "warnings": warns})
            if u.path == "/api/export":
                data = self._read_json()
                spec = data.get("spec", {})
                if not STATE["source"]:
                    return self._json({"error": "video အရင် load လုပ်ပါ"}, 400)
                import modes as modes_mod
                stk_paths = studio_core.make_stickers()
                for s in spec.get("stickers", []):
                    if not s.get("path"):
                        s["path"] = stk_paths.get(s.get("name", ""))
                mode_key = data.get("mode", "real_recap")
                spec["orig_volume"] = (0.0 if modes_mod.MODES[mode_key]["original_audio"] == "mute"
                                       else 0.12)
                src = STATE["source"]
                maxs = data.get("max_seconds")
                if maxs:
                    src = os.path.join(WORK, "preview_src.mp4")
                    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", STATE["source"],
                                    "-t", str(maxs), "-c", "copy", src], check=True)
                outp = os.path.join(OUT, "preview30.mp4" if maxs else "final_recap.mp4")
                wysiwyg_render.render_wysiwyg(
                    src, outp, spec, voice=STATE["voice"], srt=STATE["srt"],
                    music=STATE["music"])
                res = {"ok": True, "video": _media_url(outp)}
                if STATE["srt"]:
                    res["srt"] = _media_url(STATE["srt"])
                return self._json(res)
            self._json({"error": "not found"}, 404)
        except Exception as e:
            self._json({"error": str(e)[-1500:]}, 500)


if __name__ == "__main__":
    port = 7861
    try:
        import tools_bootstrap
        tools_bootstrap.ensure_tools()
        import threading
        threading.Thread(target=tools_bootstrap.ensure_whisper_gpu, daemon=True).start()
        threading.Thread(target=tools_bootstrap.ensure_voxcpm_latest, daemon=True).start()
    except Exception as e:
        print(f"[tools] bootstrap skipped: {e}")
    print(f"Team James Recap Studio (Web Editor): http://127.0.0.1:{port}")
    try:
        import webbrowser
        webbrowser.open(f"http://127.0.0.1:{port}")
    except Exception:
        pass
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
