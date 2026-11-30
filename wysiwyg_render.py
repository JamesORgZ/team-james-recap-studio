# -*- coding: utf-8 -*-
"""
Recap Studio - WYSIWYG render (Web Editor က မြင်ရတဲ့အတိုင်း အတိအကျ ထုတ်တယ်)
spec (JSON) ထဲမှာ editor ပေါ်က အရာအားလုံး ပါတယ်:
  ratio, zoom, flip, filter,
  blur_boxes: [{x,y,w,h}]              - fraction (0-1), အများကြီး ရ
  logo: {text,x,y,size,color,style}    - x,y = ဘယ်အပေါ် ထောင့် fraction
  stickers: [{path,x,y,w,start,end}]   - w = အကျယ် fraction
  texts: [{text,x,y,size,color,start,end}]
  sub_style: {color,size,bg}           - bg: none | semi | box
  orig_volume, music_volume (0-2)
ထွက်တဲ့ frame အရွယ်ကို စံ သတ်မှတ်ထားတယ် (9:16=720x1280 စသည်) - ဒါကြောင့်
editor ပေါ်က fraction တွေက ထွက်တဲ့ video မှာ အတိအကျ ကိုက်တယ်။
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import editor_core  # noqa: E402

CANON = {"9:16": (720, 1280), "16:9": (1280, 720), "1:1": (960, 960), "4:5": (1080, 1350)}
SUB_COLORS = {"white": "&H00FFFFFF", "yellow": "&H0000FFFF", "pink": "&H00B469FF",
              "cyan": "&H00FFFF00", "green": "&H0000FF00", "red": "&H000000FF",
              "orange": "&H000080FF"}


def _esc(t):
    return (t or "").replace("\\", "").replace(":", "\\:").replace("'", "").replace("%", "\\%")


def _font_for(text):
    fonts = os.path.join(HERE, "fonts")
    if any(ord(c) > 127 for c in (text or "")):
        return os.path.join(fonts, "NotoSansMyanmar-Bold.ttf")
    return os.path.join(fonts, "DejaVuSans-Bold.ttf")


def probe_dims(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                              "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                             capture_output=True, text=True)
        w, h = out.stdout.strip().split(",")
        return int(w), int(h)
    except Exception:
        return 1280, 720


def render_wysiwyg(source, out_path, spec, voice=None, srt=None, music=None):
    iw, ih = probe_dims(source)
    ratio = spec.get("ratio", "9:16")
    if ratio in CANON:
        TW, TH = CANON[ratio]
    else:
        TW, TH = iw - iw % 2, ih - ih % 2

    class _O:
        pass
    o = _O()
    o.ratio, o.zoom, o.flip, o.filter = ratio, spec.get("zoom", 120), spec.get("flip", False), spec.get("filter", "cinematic")
    o.blur_bottom = None
    vf, _ = editor_core.build_filter(o)
    vf += f",scale={TW}:{TH}"

    inputs = [source]
    if voice:
        inputs.append(voice)
    if music:
        inputs.append(music)
    sticker_specs = [s for s in spec.get("stickers", []) if s.get("path")]
    for s in sticker_specs:
        inputs.append(s["path"])
    first_sticker_idx = 1 + (1 if voice else 0) + (1 if music else 0)

    fc = [f"[0:v]{vf}[base]"]
    last = "[base]"
    n = 0

    def newlabel():
        nonlocal n
        n += 1
        return f"[w{n}]"

    # --- Blur boxes (နေရာ/အရွယ် စိတ်ကြိုက်, အများကြီး) ---
    boxes = spec.get("blur_boxes", [])
    if boxes:
        labels = [f"[sp{i}]" for i in range(len(boxes) + 1)]
        fc.append(f"{last}split={len(boxes) + 1}" + "".join(labels))
        cur = labels[0]
        for i, b in enumerate(boxes):
            bw = max(8, int(TW * float(b["w"])))
            bh = max(8, int(TH * float(b["h"])))
            bx = min(TW - bw, max(0, int(TW * float(b["x"]))))
            by = min(TH - bh, max(0, int(TH * float(b["y"]))))
            fc.append(f"[sp{i + 1}]crop={bw}:{bh}:{bx}:{by},boxblur=18:4[bb{i}]")
            nl = newlabel()
            fc.append(f"{cur}[bb{i}]overlay={bx}:{by}{nl}")
            cur = nl
        last = cur

    # --- Subtitles (SRT burn, style အလိုက်) ---
    if srt:
        ss = spec.get("sub_style", {})
        color = SUB_COLORS.get(ss.get("color", "yellow"), "&H0000FFFF")
        size = int(ss.get("size", 18))
        bg = ss.get("bg", "none")
        if bg == "box":
            style = f"BorderStyle=3,BackColour=&H00000000,Outline=10"
        elif bg == "semi":
            style = f"BorderStyle=3,BackColour=&H80000000,Outline=10"
        else:
            style = "BorderStyle=1,Outline=2"
        srt_esc = srt.replace("\\", "/").replace(":", "\\:")
        nl = newlabel()
        fc.append(f"{last}subtitles='{srt_esc}':force_style='FontName=Noto Sans Myanmar,"
                  f"FontSize={size},PrimaryColour={color},OutlineColour=&H00000000,"
                  f"{style},Alignment=2,MarginV=28'{nl}")
        last = nl

    # --- Logo ---
    logo = spec.get("logo")
    if logo and logo.get("text"):
        text = logo["text"]
        fs = int(int(logo.get("size", 28)) * TW / 720)
        lx = int(TW * float(logo.get("x", 0.35)))
        ly = int(TH * float(logo.get("y", 0.02)))
        color = logo.get("color", "yellow")
        style = logo.get("style", "plain")
        fp = _font_for(text).replace("\\", "/").replace(":", "\\:")
        if style in ("label", "tag", "bubble"):
            charw = fs * (1.0 if any(ord(c) > 127 for c in text) else 0.62)
            bw = int(charw * max(1, len(text))) + 24
            bh = fs + 22
            boxcolor = "black@0.55" if style == "label" else ("red@0.9" if style == "tag" else "white@0.9")
            if style == "bubble":
                color = "black"
            nl = newlabel()
            fc.append(f"{last}drawbox=x={lx - 8}:y={ly - 6}:w={bw}:h={bh}:color={boxcolor}:t=fill{nl}")
            last = nl
        extra = ""
        if style == "neon":
            extra = f":shadowcolor={color}:shadowx=0:shadowy=0:borderw=1:bordercolor={color}"
        nl = newlabel()
        fc.append(f"{last}drawtext=text='{_esc(text)}':fontfile='{fp}':fontsize={fs}:"
                  f"fontcolor={color}:borderw=2:bordercolor=black{extra}:x={lx}:y={ly}{nl}")
        last = nl

    # --- Stickers (နေရာ + ပြချိန် သတ်မှတ်လို့ရ) ---
    for i, s in enumerate(sticker_specs):
        sidx = first_sticker_idx + i
        sw = max(20, int(TW * float(s.get("w", 0.18))))
        sx = int(TW * float(s.get("x", 0.78)))
        sy = int(TH * float(s.get("y", 0.03)))
        st = float(s.get("start", 0))
        en = float(s.get("end", 10 ** 9))
        fc.append(f"[{sidx}:v]scale={sw}:-1[stk{i}]")
        nl = newlabel()
        fc.append(f"{last}[stk{i}]overlay={sx}:{sy}:enable='between(t,{st},{en})'{nl}")
        last = nl

    # --- Text overlays ---
    for t in spec.get("texts", []):
        if not t.get("text"):
            continue
        fs = int(int(t.get("size", 24)) * TW / 720)
        tx = int(TW * float(t.get("x", 0.1)))
        ty = int(TH * float(t.get("y", 0.5)))
        fp = _font_for(t["text"]).replace("\\", "/").replace(":", "\\:")
        st = float(t.get("start", 0))
        en = float(t.get("end", 10 ** 9))
        nl = newlabel()
        fc.append(f"{last}drawtext=text='{_esc(t['text'])}':fontfile='{fp}':fontsize={fs}:"
                  f"fontcolor={t.get('color', 'white')}:borderw=2:bordercolor=black:"
                  f"x={tx}:y={ty}:enable='between(t,{st},{en})'{nl}")
        last = nl

    # --- Audio ---
    orig_vol = float(spec.get("orig_volume", 0.12))
    music_vol = float(spec.get("music_volume", 1.0))
    vidx = 1 if voice else None
    midx = (1 + (1 if voice else 0)) if music else None
    audio_map = None
    if voice and music:
        fc.append(f"[0:a]volume={orig_vol}[orig];[{vidx}:a]volume=1.0[vo];"
                  f"[{midx}:a]volume={min(1.0, 0.2 * music_vol)}[mus];"
                  f"[orig][vo][mus]amix=inputs=3:duration=first[aout]")
        audio_map = "[aout]"
    elif voice and orig_vol > 0:
        fc.append(f"[0:a]volume={orig_vol}[orig];[{vidx}:a]volume=1.0[vo];"
                  f"[orig][vo]amix=inputs=2:duration=first[aout]")
        audio_map = "[aout]"
    elif music:
        fc.append(f"[0:a]volume=0.85[orig];[{midx}:a]volume={min(1.0, 0.2 * music_vol)}[mus];"
                  f"[orig][mus]amix=inputs=2:duration=first[aout]")
        audio_map = "[aout]"

    cmd = ["ffmpeg", "-y"]
    for i, inp in enumerate(inputs):
        if music and inp == music:
            cmd += ["-stream_loop", "-1", "-i", inp]
        else:
            cmd += ["-i", inp]
    cmd += ["-filter_complex", ";".join(fc), "-map", last]
    if audio_map:
        cmd += ["-map", audio_map]
    elif voice:
        cmd += ["-map", "1:a"]
    else:
        cmd += ["-map", "0:a"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-c:a", "aac", "-b:a", "160k", "-shortest", out_path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("render မအောင်မြင်:\n" + (r.stderr or "")[-1500:])
    return out_path


if __name__ == "__main__":
    src, outp, spec_json = sys.argv[1], sys.argv[2], sys.argv[3]
    render_wysiwyg(src, outp, json.loads(spec_json),
                   voice=sys.argv[4] if len(sys.argv) > 4 else None,
                   srt=sys.argv[5] if len(sys.argv) > 5 else None)
    print("OK", outp)
