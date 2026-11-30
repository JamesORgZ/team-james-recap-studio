# -*- coding: utf-8 -*-
"""
Team James Recap Studio - တစ်မျက်နှာတည်း Studio
Video preview + Live Preview Frame (setting ပြောင်းတိုင်း ချက်ချင်း မြင်ရ) +
Script ဇယား (ပြင်လို့ရ) + VoxCPM2 အသံ + Editor + Preview/Export အကုန် တစ်နေရာတည်း။
"""
import os
import sys

import gradio as gr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "outputs")
WORK = os.path.join(HERE, "work", "job_ui")
os.makedirs(OUT, exist_ok=True)
os.makedirs(WORK, exist_ok=True)

import studio_core  # noqa: E402

MODES = ["real_recap", "full_story", "dubbing", "smart_dubbing", "narration_dubbing"]


def _sticker_path(name):
    if not name or name == "none":
        return None
    return studio_core.make_stickers().get(name)


def _orig_volume(mode_key):
    import modes as modes_mod
    return 0.0 if modes_mod.MODES[mode_key]["original_audio"] == "mute" else 0.12


def refresh_frame(source, t, rows, ratio, zoom, flip, filt, blur_on, blur_from,
                  logo, sticker_name, sub_color, sub_size):
    """Setting တစ်ခု ပြောင်းတိုင်း frame preview အသစ် ထုတ်ပေးတယ် (live feedback)"""
    if not source or not os.path.isfile(source):
        return None
    try:
        segs = studio_core.rows_to_segments(rows)
        text = studio_core.find_segment_text(segs, float(t))
        return studio_core.frame_preview(
            source, float(t), os.path.join(WORK, "preview_frame.jpg"),
            ratio=ratio, zoom=zoom, flip=flip, filt=filt, blur_on=blur_on,
            blur_from=blur_from, logo=logo, sticker=_sticker_path(sticker_name),
            sub_text=text, sub_color=sub_color, sub_size=sub_size)
    except Exception:
        return None


def load_source(link, file_path, t, rows, ratio, zoom, flip, filt, blur_on,
                blur_from, logo, sticker_name, sub_color, sub_size):
    try:
        import pipeline
        source_in = (link or "").strip() or file_path
        if not source_in:
            return None, "", "Link သို့မဟုတ် ဖိုင် ထည့်ပါ", gr.update(), None
        video = pipeline.step_download(source_in, WORK)
        dur = studio_core.probe_duration(video) or 60
        frame = refresh_frame(video, 1.0, rows, ratio, zoom, flip, filt, blur_on,
                              blur_from, logo, sticker_name, sub_color, sub_size)
        return (video, video, f"Load ပြီးပြီ ✅ ({dur:.0f} စက္ကန့်) - "
                "Preview Frame မှာ setting တွေ စမ်းကြည့်ပါ",
                gr.update(maximum=max(10, dur), value=1.0), frame)
    except Exception as e:
        return None, "", f"မအောင်မြင်ပါ: {e}", gr.update(), None


def do_script(source, mode_key):
    try:
        import json
        import pipeline
        if not source:
            return None, "အရင် Video Load လုပ်ပါ"
        tsegs = pipeline.step_transcribe(source)
        segs, warnings = pipeline.step_script(tsegs, mode_key)
        with open(os.path.join(WORK, "segments.json"), "w", encoding="utf-8") as f:
            json.dump(segs, f, ensure_ascii=False, indent=2)
        status = f"Script ပြီးပြီ ✅ segment {len(segs)} ခု - ဇယားထဲမှာ စာသား/speaker/gender ပြင်လို့ ရတယ်"
        for w in warnings:
            status += f"\n[WARN] {w}"
        return studio_core.segments_to_rows(segs), status
    except Exception as e:
        return None, f"မအောင်မြင်ပါ: {e}"


def do_voice(rows):
    try:
        import json
        import voice_gen
        segs = studio_core.rows_to_segments(rows)
        if not segs:
            return None, "", "", "Script အရင် ထုတ်ပါ (ဇယား အလွတ် ဖြစ်နေတယ်)"
        with open(os.path.join(WORK, "segments.json"), "w", encoding="utf-8") as f:
            json.dump(segs, f, ensure_ascii=False, indent=2)
        vw, srt, warns = voice_gen.make_voice(segs, WORK)
        status = "အသံ ပြီးပြီ ✅ အောက်မှာ နားထောင်ကြည့်ပါ (SRT လည်း ထွက်ပြီ)"
        for w in warns:
            status += f"\n[WARN] {w}"
        return vw, vw, srt, status
    except Exception as e:
        return None, "", "", f"မအောင်မြင်ပါ: {e}"


def _render(source, mode_key, voice, srt, ratio, zoom, flip, filt, blur_on,
            blur_from, logo, sticker_name, sub_color, sub_size, music,
            max_seconds=None):
    if not source:
        raise RuntimeError("အရင် Video Load လုပ်ပါ")
    outp = os.path.join(OUT, "preview30.mp4" if max_seconds else "final_recap.mp4")
    return studio_core.render(
        source, outp, ratio=ratio, zoom=zoom, flip=flip, filt=filt,
        blur_on=blur_on, blur_from=blur_from, logo=logo,
        srt=srt or None, voice=voice or None,
        orig_volume=_orig_volume(mode_key), music=music or None,
        sticker=_sticker_path(sticker_name), sub_color=sub_color,
        sub_size=sub_size, max_seconds=max_seconds)


def do_preview(source, mode_key, voice, srt, ratio, zoom, flip, filt, blur_on,
               blur_from, logo, sticker_name, sub_color, sub_size, music):
    try:
        outp = _render(source, mode_key, voice, srt, ratio, zoom, flip, filt,
                       blur_on, blur_from, logo, sticker_name, sub_color,
                       sub_size, music, max_seconds=30)
        return outp, None, "Preview (30s) ပြီးပြီ ✅ Video player မှာ ကြည့်ပါ - အဆင်ပြေရင် Export နှိပ်ပါ"
    except Exception as e:
        return None, None, f"မအောင်မြင်ပါ: {e}"


def do_export(source, mode_key, voice, srt, ratio, zoom, flip, filt, blur_on,
              blur_from, logo, sticker_name, sub_color, sub_size, music):
    try:
        outp = _render(source, mode_key, voice, srt, ratio, zoom, flip, filt,
                       blur_on, blur_from, logo, sticker_name, sub_color,
                       sub_size, music)
        return outp, (srt or None), f"Export ပြီးပြီ ✅ {outp}"
    except Exception as e:
        return None, None, f"မအောင်မြင်ပါ: {e}"


with gr.Blocks(title="Team James Recap Studio") as demo:
    gr.Markdown("# 🎬 Team James Recap Studio — တစ်မျက်နှာတည်း\n"
                "ဘယ်ဘက်: Video + **Live Preview Frame** (setting ပြောင်းတိုင်း ချက်ချင်း ပြောင်းလဲမှု မြင်ရတယ်) · "
                "ညာဘက်: Source / Script / အသံ / Editor အကုန်")
    state_source = gr.State("")
    state_voice = gr.State("")
    state_srt = gr.State("")

    with gr.Row():
        with gr.Column(scale=3):
            vid_in = gr.Video(label="မူရင်း Video")
            frame_img = gr.Image(label="🖼️ Live Preview Frame (edit လုပ်နေရင်း ပြောင်းတာ ဒီမှာ ချက်ချင်း ပေါ်တယ်)",
                                 type="filepath")
            t_slider = gr.Slider(0, 60, 1, step=0.5,
                                 label="Preview အချိန် (စက္ကန့်) — ရွှေ့ပြီး ကြိုက်တဲ့ နေရာ ကြည့်ပါ")
            result_vid = gr.Video(label="Preview Video / အထွက် MP4")
            voice_audio = gr.Audio(label="ထုတ်ထားတဲ့ အသံ (နားထောင်ရန်)", type="filepath")
        with gr.Column(scale=2):
            with gr.Accordion("၁။ Video + Mode", open=True):
                link = gr.Textbox(label="Video Link (Bilibili/YouTube/TikTok)")
                mode_dd = gr.Dropdown(MODES, value="real_recap", label="Mode (Flow)")
                load_btn = gr.Button("📥 Load Video", variant="primary")
            with gr.Accordion("၂။ Script (ဇယားထဲမှာ တိုက်ရိုက် ပြင်လို့ ရတယ်)", open=True):
                seg_table = gr.Dataframe(
                    headers=studio_core.SEG_HEADERS,
                    datatype=["number", "number", "str", "str", "str", "str", "str"],
                    label="Segments — start/end (စက္ကန့်), text, type (narration/dialogue), speaker, gender, voice_id",
                    interactive=True, wrap=True)
                with gr.Row():
                    script_btn = gr.Button("✍️ Gemini Script ထုတ်")
                    voice_btn = gr.Button("🔊 အသံ ထုတ် (VoxCPM2)")
            with gr.Accordion("၃။ Editor", open=True):
                with gr.Row():
                    ratio_dd = gr.Dropdown(["original", "9:16", "16:9", "1:1", "4:5"],
                                           value="9:16", label="Ratio")
                    zoom_sl = gr.Slider(30, 150, 120, step=5, label="Fair-use Zoom %")
                    flip_cb = gr.Checkbox(label="Flip", value=False)
                filt_dd = gr.Dropdown(["none", "vivid", "cinematic", "fade", "drama", "vintage"],
                                      value="cinematic", label="Filter")
                with gr.Row():
                    blur_cb = gr.Checkbox(label="Blur box (မူရင်း စာတန်း ဖုံး)", value=True)
                    blur_sl = gr.Slider(0.60, 0.95, 0.82, step=0.01,
                                        label="Blur စတဲ့ နေရာ (0.82 = အောက်ခြေ 18%)")
                logo_tb = gr.Textbox(value="MMmovierecap", label="Logo စာသား")
                with gr.Row():
                    sticker_dd = gr.Dropdown(["none", "subscribe", "like", "bell", "follow"],
                                             value="none", label="Sticker")
                    sub_color_dd = gr.Dropdown(["white", "yellow", "pink", "cyan", "green"],
                                               value="yellow", label="စာတန်း အရောင်")
                    sub_size_sl = gr.Slider(12, 30, 18, step=1, label="စာတန်း အရွယ်")
                music_file = gr.File(label="နောက်ခံ Music (ရှိရင်)", type="filepath")
            with gr.Row():
                preview_btn = gr.Button("▶️ Preview Video (30s)", variant="secondary")
                export_btn = gr.Button("🚀 Export အပြည့်", variant="primary")
            srt_out = gr.File(label="SRT download")
            status = gr.Textbox(label="အခြေအနေ", lines=5)

    controls = [ratio_dd, zoom_sl, flip_cb, filt_dd, blur_cb, blur_sl,
                logo_tb, sticker_dd, sub_color_dd, sub_size_sl]
    frame_inputs = [state_source, t_slider, seg_table] + controls

    load_btn.click(load_source,
                   [link, vid_in, t_slider, seg_table] + controls,
                   [vid_in, state_source, status, t_slider, frame_img])
    script_btn.click(do_script, [state_source, mode_dd], [seg_table, status])
    voice_btn.click(do_voice, [seg_table],
                    [voice_audio, state_voice, state_srt, status])
    render_inputs = [state_source, mode_dd, state_voice, state_srt] + controls + [music_file]
    preview_btn.click(do_preview, render_inputs, [result_vid, srt_out, status])
    export_btn.click(do_export, render_inputs, [result_vid, srt_out, status])

    # Live preview: setting ပြောင်းတိုင်း frame အသစ်
    for c in controls + [t_slider]:
        c.change(refresh_frame, frame_inputs, [frame_img])
    seg_table.change(refresh_frame, frame_inputs, [frame_img])

if __name__ == "__main__":
    demo.launch(server_port=7861, inbrowser=True)
