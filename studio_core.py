# -*- coding: utf-8 -*-
"""
Recap Studio - တစ်မျက်နှာတည်း Studio ရဲ့ နောက်ကွယ် logic (gradio မပါ, သီးခြား စမ်းလို့ရ)
- segments ဇယား (Dataframe) <-> segments list ပြောင်း/ပြန်
- sticker PNG တွေ ထုတ် (PIL)
- render / preview render (editor_core ကို ခေါ်)
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEG_HEADERS = ["start", "end", "text", "type", "speaker", "gender", "voice_id"]


def segments_to_rows(segs):
    return [[float(s["start"]), float(s["end"]), s.get("text", ""),
             s.get("type", "narration"), s.get("speaker") or "",
             s.get("gender") or "", s.get("voice_id", "narrator")] for s in segs]


def rows_to_segments(rows):
    """Dataframe က ပြန်လာတဲ့ rows (list of lists / pandas) ကို segments list ပြောင်း။
    အလွတ် ကြောင်းတွေ ကျော်တယ်, voice_id အလွတ်ဆို type/gender ကနေ ပြန် သတ်မှတ်တယ်။"""
    if rows is None:
        return []
    if hasattr(rows, "values"):  # pandas DataFrame
        rows = rows.values.tolist()
    segs = []
    for r in rows:
        if r is None or len(r) < 3:
            continue
        try:
            start, end = float(r[0]), float(r[1])
        except (TypeError, ValueError):
            continue
        text = (r[2] or "").strip() if isinstance(r[2], str) else str(r[2] or "")
        if not text:
            continue
        seg = {"start": start, "end": end, "text": text,
               "type": (r[3] or "narration") if len(r) > 3 else "narration",
               "speaker": (r[4] or None) if len(r) > 4 else None,
               "gender": (r[5] or None) if len(r) > 5 else None}
        vid = (r[6] or "").strip() if len(r) > 6 and isinstance(r[6], str) else ""
        if not vid:
            import modes as modes_mod
            vid = modes_mod.assign_voice_id(seg, "narration_dubbing")
        seg["voice_id"] = vid
        segs.append(seg)
    segs.sort(key=lambda s: s["start"])
    return segs


STICKERS = {
    "subscribe": ("SUBSCRIBE", (220, 30, 40)),
    "like": ("LIKE", (30, 100, 220)),
    "bell": ("BELL", (230, 170, 20)),
    "follow": ("+ FOLLOW", (20, 160, 90)),
}


def make_stickers(assets_dir=None):
    """Sticker PNG တွေ မရှိသေးရင် ထုတ်ပေးတယ်. {name: path} ပြန်ပေးတယ်."""
    from PIL import Image, ImageDraw, ImageFont
    assets_dir = assets_dir or os.path.join(HERE, "assets", "stickers")
    os.makedirs(assets_dir, exist_ok=True)
    out = {}
    for name, (label, color) in STICKERS.items():
        p = os.path.join(assets_dir, f"{name}.png")
        out[name] = p
        if os.path.isfile(p):
            continue
        img = Image.new("RGBA", (420, 120), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([4, 4, 416, 116], radius=40, fill=color + (255,))
        try:
            font = ImageFont.truetype(
                os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf"), 52)
        except Exception:
            font = ImageFont.load_default()
        box = d.textbbox((0, 0), label, font=font)
        tw, th = box[2] - box[0], box[3] - box[1]
        d.text(((420 - tw) / 2, (120 - th) / 2 - 4), label, font=font,
               fill=(255, 255, 255, 255))
        img.save(p)
    return out


def find_segment_text(segs, t):
    """အချိန် t မှာ ပြောနေတဲ့ segment ရဲ့ စာသား (preview frame မှာ စာတန်း နမူနာ ပြရန်)"""
    for s in segs or []:
        if s.get("start", 0) <= t <= s.get("end", 0):
            return s.get("text", "")
    return ""


def _esc_drawtext(text):
    return (text.replace("\\", "").replace(":", "\\:").replace("'", "")
            .replace("%", "\\%").replace("\n", " "))


def frame_preview(source, t, out_path, ratio="9:16", zoom=120, flip=False,
                  filt="cinematic", blur_on=True, blur_from=0.82,
                  logo="MMmovierecap", sticker=None, sub_text="",
                  sub_color="white", sub_size=18):
    """Live Preview: source ရဲ့ အချိန် t က frame တစ်ခုကို editor setting အကုန် သုံးပြီး
    ပုံ တစ်ပုံ ထုတ်ပေးတယ် (၁ စက္ကန့် အောက်) - setting ပြောင်းတိုင်း ပြန် ခေါ်ပြီး
    ပြောင်းလဲမှုကို ချက်ချင်း မြင်ရအောင် လုပ်ထားတာ။"""
    import editor_core

    class _O:
        pass
    o = _O()
    o.ratio, o.zoom, o.flip, o.filter = ratio, zoom, flip, filt
    o.blur_bottom = blur_from if blur_on else None
    vf, complex_mode = editor_core.build_filter(o)

    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(float(t)), "-i", source]
    if sticker:
        cmd += ["-i", sticker]
    parts = []
    if complex_mode:
        parts.append(vf + "[vb]")
        last = "[vb]"
    else:
        parts.append(f"[0:v]{vf}[vb]")
        last = "[vb]"
    font = os.path.join(HERE, "fonts", "NotoSansMyanmar-Bold.ttf").replace("\\", "/").replace(":", "\\:")
    if any(ord(c) > 127 for c in (logo or "")):
        logo_font = font
    else:
        logo_font = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf").replace("\\", "/").replace(":", "\\:")
    nxt = 0
    if logo:
        parts.append(
            f"{last}drawtext=text='{_esc_drawtext(logo)}':fontfile='{logo_font}':"
            f"fontsize=30:fontcolor=yellow:borderw=2:bordercolor=black:"
            f"x=(w-text_w)/2:y=18[v{nxt}]")
        last = f"[v{nxt}]"
        nxt += 1
    if sticker:
        parts.append("[1:v]scale=180:-1[stk]")
        parts.append(f"{last}[stk]overlay=W-w-16:H-h-90[v{nxt}]")
        last = f"[v{nxt}]"
        nxt += 1
    if sub_text:
        parts.append(
            f"{last}drawtext=text='{_esc_drawtext(sub_text)}':fontfile='{font}':"
            f"fontsize={int(sub_size) * 2}:fontcolor={sub_color}:borderw=3:bordercolor=black:"
            f"x=(w-text_w)/2:y=h-70[v{nxt}]")
        last = f"[v{nxt}]"
        nxt += 1
    cmd += ["-filter_complex", ";".join(parts), "-map", last,
            "-frames:v", "1", "-q:v", "3", out_path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("frame preview မအောင်မြင်: " + (r.stderr or "")[-500:])
    return out_path


def probe_duration(source):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", source], capture_output=True, text=True)
        return float(out.stdout.strip())
    except Exception:
        return 0.0


def render(source, out_path, ratio="9:16", zoom=120, flip=False, filt="cinematic",
           blur_on=True, blur_from=0.82, logo="MMmovierecap", srt=None, voice=None,
           orig_volume=0.12, music=None, sticker=None, sub_color="white",
           sub_size=18, max_seconds=None):
    """editor_core.py ကို ခေါ်ပြီး render တယ်. max_seconds ရှိရင် preview အတွက် အရင် ဖြတ်တယ်."""
    src = source
    if max_seconds:
        src = out_path + ".preview_src.mp4"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", source,
                            "-t", str(max_seconds), "-c", "copy", src],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("preview ဖြတ်တာ မအောင်မြင်: " + (r.stderr or "")[-400:])
    cmd = [sys.executable, os.path.join(HERE, "editor_core.py"), src, out_path,
           "--ratio", ratio, "--zoom", str(int(zoom)), "--filter", filt,
           "--logo", logo or "", "--orig-volume", str(orig_volume),
           "--sub-color", sub_color, "--sub-size", str(int(sub_size))]
    if flip:
        cmd.append("--flip")
    if blur_on:
        cmd += ["--blur-bottom", str(blur_from)]
    if srt:
        cmd += ["--srt", srt]
    if voice:
        cmd += ["--voice", voice]
    if music:
        cmd += ["--music", music]
    if sticker:
        cmd += ["--sticker", sticker]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("render မအောင်မြင်:\n" + (r.stderr or "")[-1200:])
    return out_path
