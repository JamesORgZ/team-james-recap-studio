# -*- coding: utf-8 -*-
"""
TeamAlpha Recap Studio - Editor Core (ffmpeg)
Zippy_Cut_Pro မှာ လက်နဲ့ လုပ်ရတဲ့ အလုပ်တွေကို ffmpeg filter နဲ့ လုပ်ပေးတယ်:
ratio crop, fair-use zoom, flip, blur box, filter preset, subtitle burn,
logo drawtext, sticker overlay, music/voice mix.

ဒီ file က သီးခြား စမ်းလို့ ရတယ်:
    python editor_core.py input.mp4 output.mp4 --ratio 9:16 --zoom 120 --blur-bottom 0.82
"""
import argparse
import subprocess
import sys

RATIOS = {
    "original": None,
    "9:16": (9, 16),
    "16:9": (16, 9),
    "1:1": (1, 1),
    "4:5": (4, 5),
}

FILTERS = {
    "none": "",
    "vivid": "eq=saturation=1.35:contrast=1.08,unsharp=5:5:0.8",
    "cinematic": "eq=contrast=1.12:saturation=0.92:brightness=-0.02,curves=preset=medium_contrast",
    "fade": "eq=contrast=0.92:brightness=0.04:saturation=0.85",
    "drama": "eq=contrast=1.22:saturation=1.05:gamma=0.95,vignette=PI/5",
    "vintage": "eq=saturation=0.75:contrast=1.05:brightness=0.03,colorbalance=rs=0.08:gs=0.02:bs=-0.08",
}


def build_filter(opts):
    """ffmpeg -vf chain ကို တည်ဆောက်တယ်။ blur က split/boxblur/overlay သုံးတယ်။"""
    chain = []
    ratio = RATIOS.get(opts.ratio)
    if ratio:
        rw, rh = ratio
        # အလယ် crop: target ratio အတိုင်း ဖြတ်
        chain.append(
            f"crop='if(gt(iw/ih,{rw}/{rh}),ih*{rw}/{rh},iw)':"
            f"'if(gt(iw/ih,{rw}/{rh}),ih,iw*{rh}/{rw})'"
        )
    zoom = max(30, min(200, int(opts.zoom))) / 100.0
    if zoom != 1.0:
        chain.append(f"scale=iw*{zoom}:ih*{zoom},crop=iw/{zoom}:ih/{zoom}")
    if opts.flip:
        chain.append("hflip")
    f = FILTERS.get(opts.filter, "")
    if f:
        chain.append(f)
    # အထွက် အရွယ် စံ (even numbers)
    chain.append("scale=trunc(iw/2)*2:trunc(ih/2)*2")
    vf = ",".join(chain)

    # Blur box: video ကို split လုပ်ပြီး သတ်မှတ်နေရာကို boxblur လုပ် ပြန် overlay
    if opts.blur_bottom is not None:
        frac = float(opts.blur_bottom)  # 0.80 = အောက်ခြေ 20% ကို blur
        blur = (
            f"[0:v]{vf}[base];"
            f"[base]split[a][b];"
            f"[b]crop=iw:ih*{1-frac:.3f}:0:ih*{frac:.3f},boxblur=20:5[bb];"
            f"[a][bb]overlay=0:H-h"
        )
        return blur, True
    return vf, False


def build_cmd(inp, outp, opts, voice=None, music=None, srt=None,
              logo_text="MMmovierecap", sticker=None):
    vf, complex_mode = build_filter(opts)
    cmd = ["ffmpeg", "-y", "-i", inp]
    if voice:
        cmd += ["-i", voice]
    if music:
        cmd += ["-stream_loop", "-1", "-i", music]
    if sticker:
        cmd += ["-i", sticker]

    fc = []
    if complex_mode:
        fc.append(vf)
        last = "[vout]"
        fc[0] = vf + "[vout]"
    else:
        last = None
        fc.append(f"[0:v]{vf}[v0]")
        last = "[v0]"

    # Subtitle burn (မြန်မာ font လိုတယ် - fonts/NotoSansMyanmar-Bold.ttf ထား)
    if srt:
        sub_colors = {  # ASS format: &H00BBGGRR
            "white": "&H00FFFFFF", "yellow": "&H0000FFFF",
            "pink": "&H00B469FF", "cyan": "&H00FFFF00", "green": "&H0000FF00",
        }
        color = sub_colors.get(getattr(opts, "sub_color", "white"), "&H00FFFFFF")
        size = int(getattr(opts, "sub_size", 18))
        srt_esc = srt.replace("\\", "/").replace(":", "\\:")
        fc.append(
            f"{last}subtitles='{srt_esc}':force_style="
            f"'FontName=Noto Sans Myanmar,FontSize={size},PrimaryColour={color},"
            f"OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=28'[v1]"
        )
        last = "[v1]"

    # Logo text (အပေါ် အလယ်) - font file မရှိရင် logo ကျော်ပြီး ဆက်လုပ် (fail မဖြစ်အောင်)
    import os
    font_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "fonts", "NotoSansMyanmar-Bold.ttf")
    # Logo font: Latin စာသားဆို DejaVu (Myanmar font မှာ Latin glyph မရှိလို့ box ပေါ်တတ်)
    if any(ord(c) > 127 for c in (logo_text or "")):
        use_font = font_path
    else:
        use_font = os.path.join(os.path.dirname(font_path), "DejaVuSans-Bold.ttf")
        if not os.path.exists(use_font):
            use_font = font_path
    if logo_text and os.path.exists(use_font):
        txt = logo_text.replace("'", "").replace(":", "")
        fp = use_font.replace("\\", "/").replace(":", "\\:")
        fc.append(
            f"{last}drawtext=text='{txt}':fontfile='{fp}':"
            f"fontsize=28:fontcolor=yellow:borderw=2:bordercolor=black:"
            f"x=(w-text_w)/2:y=18[v2]"
        )
        last = "[v2]"
    elif logo_text:
        print("[WARN] fonts/NotoSansMyanmar-Bold.ttf not found - logo skipped")

    # Sticker overlay (ညာအောက်) - sticker index က input အစီအစဉ်ပေါ် မူတည်တယ်
    if sticker:
        sidx = 1 + (1 if voice else 0) + (1 if music else 0)
        fc.append(f"[{sidx}:v]scale=180:-1[stk]")
        fc.append(f"{last}[stk]overlay=W-w-16:H-h-90[v3]")
        last = "[v3]"

    # Audio: mode အလိုက် မူရင်း အသံ အပြုအမူ (--orig-volume):
    #   0.0  = mute (Dubbing modes - မူရင်း အသံ လုံးဝ မပါ, voice ပဲ)
    #   0.12 = duck (Narration modes - မူရင်း အသံ ပါးပါး နောက်ခံ)
    # input အစီအစဉ်: 0=video, 1=voice (ရှိရင်), နောက် music, နောက် sticker
    orig_vol = float(getattr(opts, "orig_volume", 0.12))
    vidx = 1 if voice else None
    midx = (1 + (1 if voice else 0)) if music else None
    audio_map = None
    if voice and music:
        fc.append(f"[0:a]volume={orig_vol}[orig];[{vidx}:a]volume=1.0[vo];"
                  f"[{midx}:a]volume=0.15[mus];"
                  f"[orig][vo][mus]amix=inputs=3:duration=first[aout]")
        audio_map = "[aout]"
    elif voice and orig_vol > 0:
        fc.append(f"[0:a]volume={orig_vol}[orig];[{vidx}:a]volume=1.0[vo];"
                  f"[orig][vo]amix=inputs=2:duration=first[aout]")
        audio_map = "[aout]"
    elif music:
        fc.append(f"[0:a]volume=0.85[orig];[{midx}:a]volume=0.18[mus];"
                  f"[orig][mus]amix=inputs=2:duration=first[aout]")
        audio_map = "[aout]"

    cmd += ["-filter_complex", ";".join(fc), "-map", last]

    if audio_map:
        cmd += ["-map", audio_map]
    elif voice:
        cmd += ["-map", "1:a", "-shortest"]
    else:
        cmd += ["-map", "0:a?"]

    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-c:a", "aac", "-b:a", "160k", outp]
    return cmd


def main():
    p = argparse.ArgumentParser(description="Recap Studio editor core")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--ratio", default="original", choices=list(RATIOS))
    p.add_argument("--zoom", type=int, default=100, help="Fair-use zoom %% (30-200)")
    p.add_argument("--flip", action="store_true")
    p.add_argument("--filter", default="none", choices=list(FILTERS))
    p.add_argument("--blur-bottom", type=float, default=None,
                   help="ဥပမာ 0.82 = အောက်ခြေကို blur (မူရင်း စာတန်း ဖုံးရန်)")
    p.add_argument("--srt", default=None)
    p.add_argument("--voice", default=None)
    p.add_argument("--orig-volume", type=float, default=0.12,
                   help="မူရင်း အသံ ပမာဏ: 0.0=mute (dubbing), 0.12=duck (narration)")
    p.add_argument("--sub-color", default="white",
                   choices=["white", "yellow", "pink", "cyan", "green"])
    p.add_argument("--sub-size", type=int, default=18)
    p.add_argument("--music", default=None)
    p.add_argument("--logo", default="MMmovierecap")
    p.add_argument("--sticker", default=None)
    a = p.parse_args()
    cmd = build_cmd(a.input, a.output, a, voice=a.voice, music=a.music,
                    srt=a.srt, logo_text=a.logo, sticker=a.sticker)
    print(" ".join(cmd))
    r = subprocess.run(cmd)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
