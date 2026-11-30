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
_cooldown_until = {}                   # key နံပါတ် -> ဒီအချိန် အထိ 429 cooldown (epoch)
_last_good = {"idx": None}             # နောက်ဆုံး အောင်မြင်ခဲ့တဲ့ key - အဲဒီက စလှည့်တယ်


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
    import time as _time
    now = _time.time()
    all_idx = [i for i in range(1, len(keys) + 1) if i not in _dead_key_idx]
    # အစဉ်: နောက်ဆုံး ကောင်းတဲ့ key က စ, ပြီးမှ ကျန်တာ; cooldown ထဲ ရှိတဲ့ key ကို
    # လုံးဝ မခေါ်ဘဲ ကျော်တယ် (429 တွေ ထပ်ခါထပ်ခါ မဖြစ်အောင်)
    ready = [i for i in all_idx if _cooldown_until.get(i, 0) <= now]
    if _last_good["idx"] in ready:
        ready.remove(_last_good["idx"])
        ready.insert(0, _last_good["idx"])
    order = ready if ready else all_idx
    tried = 0
    last_err = None
    for idx in order:
        key = keys[idx - 1]
        tried += 1
        try:
            text = _call_gemini(key, prompt)
            _last_good["idx"] = idx
            skipped_cd = len(all_idx) - len(ready)
            print(f"      Gemini OK: key #{idx} (စမ်းခဲ့တာ {tried} ခု, "
                  f"dead {len(_dead_key_idx)} ခု, cooldown ကျော် {skipped_cd} ခု)")
            return text, idx, tried
        except GeminiKeyError as e:
            last_err = e
            if e.code in DEAD_CODES:
                _dead_key_idx.add(idx)
                print(f"      key #{idx}: HTTP {e.code} - dead, ကျော်မယ်")
            elif e.code == 429:
                _cooldown_until[idx] = _time.time() + 65
                print(f"      key #{idx}: HTTP 429 - quota, 65s cooldown မှတ်ထားမယ်")
            else:
                _cooldown_until[idx] = _time.time() + 20
                print(f"      key #{idx}: HTTP {e.code} - overload, 20s cooldown")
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


def _script_call(prompt, keys):
    """Gemini ခေါ်ပြီး segments parse တယ်; parse ကျရင် JSON-only နဲ့ တစ်ခါ ပြန် တောင်းတယ်။"""
    raw, _u, _t = call_gemini_rotating(prompt, keys)
    _save_raw(raw)
    try:
        return _parse_segments(raw)
    except RuntimeError:
        raw2, _u2, _t2 = call_gemini_rotating(
            prompt + "\n\nIMPORTANT: Respond with ONLY a valid JSON array. "
                     "No explanation, no markdown, no other text.", keys)
        _save_raw(raw2)
        return _parse_segments(raw2)


def _timed_text(segs):
    return "\n".join(f"[{s['start']:.1f}-{s['end']:.1f}] {s['text']}" for s in segs)


def _overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def _script_dubbing(transcript_segments, mode_key, keys, progress_cb=None):
    """Dubbing/Smart Dubbing အတွက်: မူရင်း စာကြောင်း တစ်ကြောင်းစီ ကို segment
    တစ်ခုစီ အတိအကျ ပြန်တယ်။ Batch (25 ကြောင်း) လိုက် Gemini ပို့ပြီး
    အရေအတွက် တူရင် အချိန် ကို မူရင်း ကြောင်း ကနေ အတိအကျ ကူးတယ် (timing
    တိတိကျကျ)။ ကျန်သွားတဲ့ ကြောင်း မှန်သမျှ fill call နဲ့ ပြန် ဖြည့်တယ်။"""
    batches = [transcript_segments[i:i + 25]
               for i in range(0, len(transcript_segments), 25)]
    out, missing = [], []
    for bi, batch in enumerate(batches):
        if progress_cb:
            progress_cb(bi, len(batches))
        prompt = modes_mod.build_gemini_prompt(mode_key, _timed_text(batch))
        segs = _script_call(prompt, keys)
        if len(segs) == len(batch):
            for src, s in zip(batch, segs):
                s["start"], s["end"] = src["start"], src["end"]
                out.append(s)
        else:
            covered = set()
            for s in segs:
                best, bov = None, 0.0
                for li, src in enumerate(batch):
                    ov = _overlap(float(s.get("start", 0)), float(s.get("end", 0)),
                                  src["start"], src["end"])
                    if ov > bov:
                        best, bov = li, ov
                if best is not None and bov > 0:
                    s["start"], s["end"] = batch[best]["start"], batch[best]["end"]
                    covered.add(best)
                    out.append(s)
            for li, src in enumerate(batch):
                if li not in covered:
                    missing.append(src)
    # --- fill: ကျန်တဲ့ ကြောင်း တွေ ကို 10 ကြောင်း စီ ပြန် တောင်းတယ် ---
    still = []
    for i in range(0, len(missing), 10):
        fb = missing[i:i + 10]
        prompt = modes_mod.build_gemini_prompt(mode_key, _timed_text(fb))
        try:
            segs = _script_call(prompt, keys)
        except Exception:
            still.extend(fb)
            continue
        if len(segs) == len(fb):
            for src, s in zip(fb, segs):
                s["start"], s["end"] = src["start"], src["end"]
                out.append(s)
        else:
            used = set()
            for src in fb:
                hit = None
                for si, s in enumerate(segs):
                    if si in used:
                        continue
                    if _overlap(float(s.get("start", 0)), float(s.get("end", 0)),
                                src["start"], src["end"]) > 0:
                        hit = si
                        break
                if hit is not None:
                    used.add(hit)
                    segs[hit]["start"], segs[hit]["end"] = src["start"], src["end"]
                    out.append(segs[hit])
                else:
                    still.append(src)
    if progress_cb:
        progress_cb(len(batches), len(batches))
    info = (f"Dialogue coverage: {len(transcript_segments) - len(still)}/"
            f"{len(transcript_segments)} ကြောင်း"
            + (f" - {len(still)} ကြောင်း မရသေးပါ ⚠️" if still else " (အပြည့် ✅)"))
    return out, info


def step_script(transcript_segments, mode_key, keys=None, progress_cb=None):
    """Timed transcript + mode prompt -> Myanmar segments (validated).
    v16: အချိန် window (200s) အလိုက် ခွဲပို့ပြီး coverage စည်းကမ်း အပြည့် ပါတယ်။
    Window တစ်ခု segment နည်းလွန်းရင် တစ်ခါ ပြန် တောင်းတယ်။ နောက်ဆုံးမှာ
    ကွက်လပ် (>25s) တွေ ကို gap-fill call တွေ နဲ့ ဖြည့်တယ် - ဇာတ်ကား တစ်ခုလုံး
    အပြည့် ပါအောင် စက်မှု နည်းနဲ့ အာမခံတယ်။"""
    keys = keys if keys is not None else load_keys()
    if not keys:
        raise RuntimeError("GEMINI_API_KEYS မရှိပါ - .env ထဲမှာ ထည့်ပါ "
                           "(gemini_keys.txt ထဲမှာ တစ်ကြောင်း တစ်ခု ထည့်လည်း ရတယ်)")
    if not transcript_segments:
        raise RuntimeError("transcript အလွတ် - Whisper က စကား မဖမ်းမိပါ")
    narration_mode = mode_key in ("real_recap", "full_story", "narration_dubbing")

    # --- Dubbing modes: စာကြောင်း တစ်ကြောင်းစီ အတိအကျ engine ---
    if mode_key in ("dubbing", "smart_dubbing"):
        all_segs, info = _script_dubbing(
            transcript_segments, mode_key, keys, progress_cb)
        all_segs.sort(key=lambda s: float(s.get("start", 0)))
        for s in all_segs:
            s.setdefault("type", "dialogue")
            s.setdefault("speaker", None)
            s.setdefault("gender", None)
            s["voice_id"] = modes_mod.assign_voice_id(s, mode_key)
        errors, warnings = modes_mod.validate_segments(all_segs, mode_key)
        if errors:
            raise RuntimeError("Segments စစ်ဆေးမှု မအောင်: " + "; ".join(errors))
        return all_segs, [info] + warnings

    # --- time windows (~200s each) ---
    windows = []
    cur, wstart = [], None
    for s in transcript_segments:
        if wstart is None:
            wstart = s["start"]
        if s["start"] - wstart >= 200 and cur:
            windows.append(cur)
            cur, wstart = [], s["start"]
        cur.append(s)
    if cur:
        windows.append(cur)

    all_segs = []
    for wi, wsegs in enumerate(windows):
        if progress_cb:
            progress_cb(wi, len(windows))
        wa, wb = wsegs[0]["start"], wsegs[-1]["end"]
        prompt = modes_mod.build_gemini_prompt(
            mode_key, _timed_text(wsegs), window=(wa, wb) if narration_mode else None)
        segs = _script_call(prompt, keys)
        if narration_mode:
            expect_min = max(3, int((wb - wa) // 25))
            if len(segs) < expect_min:
                prompt2 = prompt + (
                    f"\n\nသတိပေး: ခုနက အဖြေမှာ segment {len(segs)} ခုပဲ ပါပြီး "
                    f"နည်းလွန်း ပါတယ်။ ဒီ အပိုင်းမှာ အနည်းဆုံး segment {expect_min} ခု "
                    "ပါအောင် အသေးစိတ် ပြန် ရေးပါ။")
                segs2 = _script_call(prompt2, keys)
                if len(segs2) > len(segs):
                    segs = segs2
        all_segs.extend(segs)

    # --- gap fill (narration modes): >25s ကွက်လပ် မှန်သမျှ ဖြည့်တယ် ---
    span_a = transcript_segments[0]["start"]
    span_b = transcript_segments[-1]["end"]
    if narration_mode and all_segs:
        all_segs.sort(key=lambda s: float(s.get("start", 0)))
        gaps, prev = [], span_a
        for s in all_segs:
            if float(s["start"]) - prev > 25:
                gaps.append((prev, float(s["start"])))
            prev = max(prev, float(s["end"]))
        if span_b - prev > 25:
            gaps.append((prev, span_b))
        for ga, gb in gaps[:8]:
            wsegs = [s for s in transcript_segments
                     if s["end"] > ga - 5 and s["start"] < gb + 5]
            if not wsegs:
                continue
            prompt = modes_mod.build_gemini_prompt(
                mode_key, _timed_text(wsegs), window=(ga, gb))
            try:
                all_segs.extend(_script_call(prompt, keys))
            except Exception:
                pass

    # --- line safety net (narration modes): segment တစ်ခုနဲ့မှ မထပ်တဲ့
    # မူရင်း စာကြောင်း တွေ ကို 10 ကြောင်း စီ ပြန် ဖြည့်တယ် ---
    if narration_mode and all_segs:
        uncovered = []
        for ln in transcript_segments:
            if not any(_overlap(ln["start"], ln["end"],
                                float(s.get("start", 0)), float(s.get("end", 0))) > 0.3
                       for s in all_segs):
                uncovered.append(ln)
        for i in range(0, len(uncovered), 10):
            fb = uncovered[i:i + 10]
            prompt = modes_mod.build_gemini_prompt(
                mode_key, _timed_text(fb), window=(fb[0]["start"], fb[-1]["end"]))
            try:
                all_segs.extend(_script_call(prompt, keys))
            except Exception:
                pass
    if progress_cb:
        progress_cb(len(windows), len(windows))

    all_segs.sort(key=lambda s: float(s.get("start", 0)))
    for s in all_segs:
        s.setdefault("type", modes_mod.MODES[mode_key]["segment_types"][0])
        s.setdefault("speaker", None)
        s.setdefault("gender", None)
        s["voice_id"] = modes_mod.assign_voice_id(s, mode_key)
    errors, warnings = modes_mod.validate_segments(all_segs, mode_key)
    if errors:
        raise RuntimeError("Segments စစ်ဆေးမှု မအောင်: " + "; ".join(errors))
    if narration_mode and all_segs:
        covered, prev = 0.0, span_a
        for s in all_segs:
            st, en = float(s["start"]), float(s["end"])
            if st > prev:
                covered += 0.0
            covered += max(0.0, en - max(st, prev))
            prev = max(prev, en)
        pct = int(covered / max(span_b - span_a, 1) * 100)
        warnings = [f"Script coverage: {pct}% (segment {len(all_segs)} ခု)"] + warnings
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
