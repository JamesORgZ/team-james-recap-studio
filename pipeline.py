# -*- coding: utf-8 -*-
"""
TeamAlpha Recap Studio - Auto Pipeline (V2)
Stage A (အခု): Link/File -> download -> Whisper transcribe -> Gemini script (mode အလိုက်)
              -> segments.json (အသံ + SRT ရဲ့ single source of truth)
Stage B (နောက်): segments -> PC worker VoxCPM2 အသံ (voice_id အလိုက်) -> sync_voice ဆက်
Stage C (နောက်): editor_core render -> MP4 + SRT

Env: GEMINI_API_KEYS=key1,key2,...  (.env သို့မဟုတ် environment)
CLI:
  python pipeline.py "https://www.bilibili.com/video/BV..." --mode real_recap --out work/job1
  python pipeline.py movie.mp4 --mode smart_dubbing --out work/job2
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modes as modes_mod  # noqa: E402

GEMINI_URL = ("https://generativelanguage.googleapis.com/v1beta/models/"
              "{model}:generateContent")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")


DEAD_CODES = {400, 402, 403, 404}     # ဒီ key အတွက် အမြဲ မရ (access မရှိ/credit ကုန်/model မရ)
QUOTA_CODES = {429, 500, 502, 503}    # ခဏ မရ (quota/overload) - ဒီ call ပဲ ကျော်
_dead_key_idx = set()                  # ဒီ run အတွင်း dead လို့ မှတ်ထားတဲ့ key နံပါတ်တွေ


def load_keys():
    """Key အများကြီး စုနည်း ၂ မျိုး (ပေါင်းပြီး ထပ်နေတာ ဖယ်တယ်):
    1) .env ထဲမှာ GEMINI_API_KEYS=key1,key2,key3,...
    2) Studio folder ထဲမှာ gemini_keys.txt ဖိုင် - တစ်ကြောင်း key တစ်ခု
       (# နဲ့ စတဲ့ ကြောင်း, အလွတ် ကြောင်း ကျော်တယ်)
    """
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    keys = []
    raw = os.environ.get("GEMINI_API_KEYS", "") or ""
    keys += [k.strip() for k in raw.split(",") if k.strip()]
    single = (os.environ.get("GEMINI_API_KEY", "") or "").strip()
    if single:
        keys.append(single)
    keys_file = os.environ.get("GEMINI_KEYS_FILE") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "gemini_keys.txt")
    if os.path.isfile(keys_file):
        with open(keys_file, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    keys.append(line)
    seen, out = set(), []
    for k in keys:
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def step_download(source, work_dir):
    """URL ဆိုရင် yt-dlp နဲ့ ဆွဲတယ်, ဖိုင် ဆိုရင် ကူးထည့်တယ်။ video path ပြန်ပေးတယ်။"""
    os.makedirs(work_dir, exist_ok=True)
    if os.path.isfile(source):
        dest = os.path.join(work_dir, "source" + os.path.splitext(source)[1])
        if os.path.abspath(source) != os.path.abspath(dest):
            import shutil
            shutil.copyfile(source, dest)
        return dest
    out_tmpl = os.path.join(work_dir, "source.%(ext)s")
    cmd = [sys.executable, "-m", "yt_dlp", "-f", "bv*+ba/b", "--merge-output-format", "mp4",
           "-o", out_tmpl, source]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("yt-dlp download failed:\n" + (r.stderr or "")[-800:])
    for f in os.listdir(work_dir):
        if f.startswith("source."):
            return os.path.join(work_dir, f)
    raise RuntimeError("download ပြီးပေမယ့် ဖိုင် မတွေ့ပါ")


def _add_nvidia_dll_dirs():
    """pip nvidia-* package တွေ ရှိရင် သူတို့ bin folder ကို DLL search ထဲ ထည့်တယ်
    (cublas64_12.dll မတွေ့တဲ့ ပြဿနာ အတွက်)"""
    import importlib
    for pkg in ("nvidia.cublas", "nvidia.cudnn", "nvidia.cuda_runtime", "nvidia.cufft"):
        try:
            m = importlib.import_module(pkg)
            # nvidia-* တွေက namespace package - __file__ က None ဖြစ်တတ်လို့ __path__ သုံးတယ်
            if getattr(m, "__file__", None):
                base = os.path.dirname(m.__file__)
            else:
                base = list(m.__path__)[0]
            for sub in ("bin", "lib"):
                d = os.path.join(base, sub)
                if os.path.isdir(d):
                    try:
                        os.add_dll_directory(d)
                    except Exception:
                        pass
                    os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
        except Exception:
            continue


def step_transcribe(video_path, model_size="small", progress_cb=None):
    """faster-whisper နဲ့ မူရင်း စကား segments [{start,end,text}] ထုတ်တယ်။
    GPU (cuda) အရင် စမ်းတယ် - cublas စတဲ့ error တစ်ခုခု တက်ရင် CPU int8 နဲ့
    အလိုအလျောက် ပြန် လုပ်တယ် (crash မဖြစ်ဘူး)။"""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise RuntimeError(
            "faster-whisper မသွင်းရသေးပါ - recap bot ရဲ့ install_whisper.bat နဲ့ "
            "သွင်းပါ (av==18.1.0 pin ပါပြီး), သို့မဟုတ် pip install faster-whisper")
    _add_nvidia_dll_dirs()

    def _run(device, ctype):
        model = WhisperModel(model_size, device=device, compute_type=ctype)
        segments, info = model.transcribe(video_path, vad_filter=True)
        total = getattr(info, "duration", 0) or 0
        out = []
        # generator ကို ဒီထဲမှာပဲ အပြည့် ဖတ်တယ် - error က ဒီမှာ တက်တတ်လို့
        for s in segments:
            if s.text.strip():
                out.append({"start": round(s.start, 2), "end": round(s.end, 2),
                            "text": s.text.strip()})
            if progress_cb and total:
                progress_cb(min(99, int(s.end / total * 100)),
                            f"Whisper စကား→စာသား ({device})")
        return out

    try:
        return _run("cuda", "float16")
    except Exception as e:
        print(f"[whisper] GPU မရပါ ({e}) - CPU int8 နဲ့ ပြန် လုပ်မယ် (နည်းနည်း ကြာနိုင်တယ်)")
        return _run("cpu", "int8")


class GeminiKeyError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(f"HTTP {code}")


def _call_gemini(key, prompt):
    import requests
    r = requests.post(GEMINI_URL.format(model=MODEL),
                      params={"key": key},
                      json={"contents": [{"parts": [{"text": prompt}]}],
                            "generationConfig": {"temperature": 0.4,
                                                 "maxOutputTokens": 8192}},
                      timeout=120)
    if r.status_code != 200:
        raise GeminiKeyError(r.status_code)
    data = r.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def call_gemini_rotating(prompt, keys):
    """Key တစ်ခုပြီး တစ်ခု လှည့်သုံးတယ်:
    dead (400/402/403/404) -> ဒီ run တစ်လျှောက် ကျော်, quota (429/5xx) -> ဒီ call ပဲ ကျော်။
    အောင်မြင်ရင် (အထွက် စာ, သုံးလိုက်တဲ့ key နံပါတ်, စမ်းခဲ့တဲ့ အရေအတွက်) ပြန်ပေးတယ်။
    Key တန်ဖိုးကို ဘယ်တော့မှ print မလုပ်ဘူး - နံပါတ် ပဲ ပြတယ်။
    """
    tried = 0
    last_err = None
    for idx, key in enumerate(keys, 1):
        if idx in _dead_key_idx:
            continue
        tried += 1
        try:
            text = _call_gemini(key, prompt)
            print(f"      Gemini OK: key #{idx} (စမ်းခဲ့တာ {tried} ခု, "
                  f"dead မှတ်ထားတာ {len(_dead_key_idx)} ခု)")
            return text, idx, tried
        except GeminiKeyError as e:
            last_err = e
            if e.code in DEAD_CODES:
                _dead_key_idx.add(idx)
                print(f"      key #{idx}: HTTP {e.code} - dead, ကျော်မယ်")
            else:
                print(f"      key #{idx}: HTTP {e.code} - quota/overload, နောက် key")
            continue
        except Exception as e:
            last_err = e
            print(f"      key #{idx}: {type(e).__name__} - နောက် key")
            continue
    raise RuntimeError(
        f"Gemini key {len(keys)} ခုလုံး မအောင်မြင်ပါ (နောက်ဆုံး error: {last_err}). "
        "key အသစ်တွေ gemini_keys.txt ထဲ ထပ်ထည့်ပါ သို့မဟုတ် ကိုယ်ပိုင် AI Studio key သုံးပါ")


def _parse_segments(text):
    m = re.search(r"\[.*\]", text, re.S)
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            pass
    # အထွက် token ပြည့်ပြီး JSON အလယ်မှာ ပြတ်သွားရင် နောက်ဆုံး ပြည့်စုံတဲ့
    # object အထိ ဖြတ်ပြီး array ပိတ်ပြီး ကယ်တယ်
    start = text.find("[")
    if start >= 0:
        last_obj = text.rfind("}")
        if last_obj > start:
            try:
                return json.loads(text[start:last_obj + 1] + "]")
            except Exception:
                pass
    raise RuntimeError("Gemini အထွက်ထဲမှာ JSON segments မတွေ့ပါ")


def _save_raw(text):
    try:
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "gemini_raw.txt"), "a", encoding="utf-8") as f:
            f.write("\n=====\n" + (text or "")[:8000])
    except Exception:
        pass


def step_script(transcript_segments, mode_key, keys=None, progress_cb=None):
    """Timed transcript + mode prompt -> Myanmar segments (validated).
    ရှည်တဲ့ video အတွက် transcript ကို အပိုင်းလိုက် ခွဲပို့တယ် (အရင် က
    ပထမ 14000 လုံးပဲ ပို့တာ - အခု အပြည့် ရတယ်), အပိုင်း တစ်ခု parse ကျရင်
    JSON သီးသန့် ထပ်တောင်းပြီး ပြင် ကြိုးစားတယ်။"""
    keys = keys if keys is not None else load_keys()
    if not keys:
        raise RuntimeError("GEMINI_API_KEYS မရှိပါ - .env ထဲမှာ ထည့်ပါ "
                           "(gemini_keys.txt ထဲမှာ တစ်ကြောင်း တစ်ခု ထည့်လည်း ရတယ်)")
    lines = [f"[{s['start']:.1f}-{s['end']:.1f}] {s['text']}"
             for s in transcript_segments]
    chunks, cur, size = [], [], 0
    for ln in lines:
        if size + len(ln) > 11000 and cur:
            chunks.append("\n".join(cur))
            cur, size = [], 0
        cur.append(ln)
        size += len(ln)
    if cur:
        chunks.append("\n".join(cur))

    all_segs = []
    for ci, chunk in enumerate(chunks):
        if progress_cb:
            progress_cb(ci, len(chunks))
        prompt = modes_mod.build_gemini_prompt(mode_key, chunk)
        raw, _u, _t = call_gemini_rotating(prompt, keys)
        _save_raw(raw)
        try:
            segs = _parse_segments(raw)
        except RuntimeError:
            raw2, _u2, _t2 = call_gemini_rotating(
                prompt + "\n\nIMPORTANT: Respond with ONLY a valid JSON array. "
                         "No explanation, no markdown, no other text.", keys)
            _save_raw(raw2)
            segs = _parse_segments(raw2)
        all_segs.extend(segs)
    if progress_cb:
        progress_cb(len(chunks), len(chunks))

    all_segs.sort(key=lambda s: float(s.get("start", 0)))
    for s in all_segs:
        s.setdefault("type", modes_mod.MODES[mode_key]["segment_types"][0])
        s.setdefault("speaker", None)
        s.setdefault("gender", None)
        s["voice_id"] = modes_mod.assign_voice_id(s, mode_key)
    errors, warnings = modes_mod.validate_segments(all_segs, mode_key)
    if errors:
        raise RuntimeError("Segments စစ်ဆေးမှု မအောင်: " + "; ".join(errors))
    return all_segs, warnings


def run(source, mode_key, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    print(f"[1/3] Download/import: {source}")
    video = step_download(source, out_dir)
    print(f"      -> {video}")
    print("[2/3] Whisper transcribe...")
    tsegs = step_transcribe(video)
    with open(os.path.join(out_dir, "transcript.json"), "w", encoding="utf-8") as f:
        json.dump(tsegs, f, ensure_ascii=False, indent=2)
    print(f"      -> {len(tsegs)} transcript segments")
    print(f"[3/3] Gemini script (mode={mode_key})...")
    segs, warnings = step_script(tsegs, mode_key)
    out_json = os.path.join(out_dir, "segments.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(segs, f, ensure_ascii=False, indent=2)
    print(f"      -> {len(segs)} script segments, saved: {out_json}")
    for w in warnings:
        print("[WARN]", w)
    return out_json


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Recap Studio auto pipeline (Stage A)")
    p.add_argument("source", help="video URL သို့မဟုတ် local file")
    p.add_argument("--mode", default="real_recap", choices=list(modes_mod.MODES))
    p.add_argument("--out", default="work/job1")
    a = p.parse_args()
    run(a.source, a.mode, a.out)
