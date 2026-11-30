# -*- coding: utf-8 -*-
"""
TeamAlpha Recap Studio - Recap Modes (Flow များ)
Zippy_Cut_Pro flow ရွေးချယ်မှု မျက်နှာပြင်က mode တွေ + James ထပ်ထည့်တဲ့ Smart Dubbing။

Segment schema (modes အားလုံး သုံးတယ်):
  {start, end, text, type: "narration"|"dialogue",
   speaker: "S1"|"S2"|..., gender: "male"|"female"|null, voice_id: str}
voice_id ကို mode + type + gender ကနေ သတ်မှတ်တယ်:
  narration -> "narrator" / dialogue male -> "male" / dialogue female -> "female"
PC worker က voice_id အလိုက် voice library ထဲက clone အသံ ရွေးထုတ်တယ်။
sync_voice.py က segment တစ်ခုချင်းကို start နေရာအတိအကျ တင်တာမို့
အသံ လဲပြောတာက sync မပျက်ဘူး။
"""

# မြန်မာ ပြောနှုန်း ခန့်မှန်း: ၁ စက္ကန့် ~ စာလုံး ၉ လုံး (နေရာခြား မပါ)
CHARS_PER_SEC = 9.0

MODES = {
    "real_recap": {
        "name_mm": "Real Recap",
        "desc": "ဇာတ်လမ်း တစ်ခုလုံးကို third-person recap ပုံစံ အတိုချုံး ပြန်ပြော (highlight အဓိက, အထွက် တို)",
        "original_audio": "duck",        # မူရင်း အသံ နှိမ့်ထား
        "needs_diarization": False,
        "needs_gender": False,
        "segment_types": ["narration"],
    },
    "full_story": {
        "name_mm": "ဇာတ်လမ်းတစ်ခုလုံးပြော",
        "desc": "ဇာတ်လမ်း အစ-အဆုံး အပြည့်အစုံ third-person နဲ့ ပြန်ပြော (မချုံ့ဘူး, အထွက် ရှည်)",
        "original_audio": "duck",
        "needs_diarization": False,
        "needs_gender": False,
        "segment_types": ["narration"],
    },
    "dubbing": {
        "name_mm": "Dubbing Recap",
        "desc": "ဇာတ်ကောင်တွေ ပြောတဲ့ စကားအတိုင်း တစ်ကြောင်းချင်း မြန်မာ ပြန်ပြော, မူရင်း အသံ လုံးဝ ဖျောက်",
        "original_audio": "mute",        # မူရင်း အသံ လုံးဝ မပါ
        "needs_diarization": True,
        "needs_gender": False,
        "segment_types": ["dialogue"],
    },
    "smart_dubbing": {
        "name_mm": "Smart Dubbing",
        "desc": "Dubbing + ယောကျာ်း ဇာတ်ကောင်ဆို ယောကျာ်း clone အသံ, မိန်းကလေး ဆိုင် မိန်းကလေး clone အသံ အလိုအလျောက် လဲပြော",
        "original_audio": "mute",
        "needs_diarization": True,
        "needs_gender": True,
        "segment_types": ["dialogue"],
    },
    "narration_dubbing": {
        "name_mm": "Narration + Dubbing",
        "desc": "ဇာတ်ကြောင်း ပြောတဲ့ နေရာ narrator အသံ, ဇာတ်ကောင် စကားပြောတဲ့ နေရာ dubbing အသံ (gender အလိုက်)",
        "original_audio": "mute",
        "needs_diarization": True,
        "needs_gender": True,
        "segment_types": ["narration", "dialogue"],
    },
}


def assign_voice_id(seg, mode_key):
    """segment တစ်ခုအတွက် သုံးရမယ့် clone အသံ id ကို ပြန်ပေးတယ်။"""
    mode = MODES[mode_key]
    if seg.get("type") == "narration" or mode_key in ("real_recap", "full_story"):
        return "narrator"
    if mode["needs_gender"]:
        return "female" if seg.get("gender") == "female" else "male"
    return "male"  # dubbing (gender မခွဲ) - default clone အသံ တစ်ခု တည်း


def build_gemini_prompt(mode_key, transcript):
    """mode အလိုက် Gemini ကို ပေးမယ့် prompt။ အထွက် = JSON segments ပဲ။"""
    mode = MODES[mode_key]
    base_tail = (
        "\n\nအထွက်ကို JSON array တစ်ခုတည်း ပဲ ပြန်ပေးပါ (အခြား စာ မရေးပါနဲ့):\n"
        '[{"start": 0.0, "end": 3.2, "text": "မြန်မာ စာသား", '
        '"type": "narration", "speaker": null, "gender": null}, ...]\n'
        "start/end က မူရင်း transcript ရဲ့ အချိန်တွေ ဖြစ်ရမယ်။"
    )
    if mode_key == "real_recap":
        body = ("အောက်ပါ ဇာတ်လမ်း transcript ကို third-person (ဘေးက ပြန်ပြောတဲ့) "
                "recap ပုံစံနဲ့ အတိုချုံး မြန်မာလို ပြန်ရေးပါ။ အရေးကြီး အချက် တွေ ပဲ ယူပါ။ "
                "Segment တိုင်းက type='narration' ဖြစ်ရမယ်။")
    elif mode_key == "full_story":
        body = ("အောက်ပါ ဇာတ်လမ်း transcript ကို အစ က နေ အဆုံး အပြည့်အစုံ "
                "third-person နဲ့ မြန်မာလို ပြန်ပြောပါ။ ဇာတ်ကွက် မကျော်ပါနဲ့, မချုံ့ပါနဲ့။ "
                "Segment တိုင်းက type='narration' ဖြစ်ရမယ်။")
    elif mode_key in ("dubbing", "smart_dubbing"):
        body = ("အောက်ပါ transcript က ဇာတ်ကောင် တွေ ပြောတဲ့ စကား တွေ ဖြစ်တယ်။ "
                "တစ်ကြောင်းချင်းကို အဓိပ္ပာယ် တူညီစွာ မြန်မာလို ဘာသာပြန်ပါ, "
                "ဇာတ်ကြောင်း ထပ် မဖြည့်ပါနဲ့။ Segment တိုင်းက type='dialogue' ဖြစ်ပြီး "
                "ပြောသူ speaker (S1, S2, ...) ကို ခွဲပေးပါ။ "
                + ("ပြောသူရဲ့ gender (male/female) ကိုပါ ခန့်မှန်း ထည့်ပေးပါ။ "
                   if mode_key == "smart_dubbing" else "")
                + f"အရေးကြီး: စာသား တစ်ကြောင်းချင်းက သူ့ အချိန် slot ({CHARS_PER_SEC:.0f} လုံး/စက္ကန့် ခန့်) "
                  "အတွင်း ပြောလို့ ပြီးနိုင်တဲ့ အရှည် ပဲ ဖြစ်ရမယ် — ဒါမှ အသံနဲ့ နှုတ်ခမ်း/ဇာတ်ကွက် sync ကျမယ်။")
    else:  # narration_dubbing
        body = ("အောက်ပါ transcript ကို ခွဲခြမ်းပါ: ဇာတ်ကြောင်း ရှင်းပြတဲ့ အပိုင်းကို "
                "type='narration' အဖြစ် third-person မြန်မာ ပြန်ရေးပြီး, ဇာတ်ကောင် "
                "တကယ် ပြောတဲ့ စကား ကို type='dialogue' အဖြစ် တစ်ကြောင်းချင်း ဘာသာပြန်ပါ။ "
                "Dialogue မှာ speaker (S1, S2, ...) နဲ့ gender (male/female) ထည့်ပေးပါ။ "
                f"Dialogue စာသားက သူ့ slot ({CHARS_PER_SEC:.0f} လုံး/စက္ကန့် ခန့်) အတွင်း ပြောနိုင်တဲ့ အရှည် ဖြစ်ရမယ်။")
    return body + base_tail + "\n\nTranscript:\n" + transcript


def validate_segments(segments, mode_key):
    """segments ကို စစ်တယ်: (errors, warnings) ပြန်ပေးတယ်။"""
    errors, warnings = [], []
    mode = MODES[mode_key]
    prev_end = 0.0
    for i, seg in enumerate(segments):
        tag = f"segment {i + 1}"
        if seg.get("end", 0) <= seg.get("start", 0):
            errors.append(f"{tag}: end <= start")
        if seg.get("start", 0) < prev_end - 0.05:
            warnings.append(f"{tag}: အရင် segment နဲ့ အချိန် ထပ်နေတယ်")
        prev_end = max(prev_end, seg.get("end", 0))
        if seg.get("type") not in mode["segment_types"]:
            errors.append(f"{tag}: type '{seg.get('type')}' က {mode_key} mode မှာ မရှိဘူး")
        if seg.get("type") == "dialogue":
            slot = seg["end"] - seg["start"]
            chars = len(seg.get("text", "").replace(" ", ""))
            if chars > slot * CHARS_PER_SEC * 1.3:
                warnings.append(
                    f"{tag}: စာသား {chars} လုံး, slot {slot:.1f}s - "
                    "ပြောရင် အချိန် ကျော်နိုင်တယ် (စာတို ပြန်ရေးရန်)")
            if mode["needs_gender"] and seg.get("gender") not in ("male", "female"):
                warnings.append(f"{tag}: gender မသိရ - default 'male' အသံ သုံးမယ်, editor မှာ ပြင်နိုင်တယ်")
    return errors, warnings


if __name__ == "__main__":
    # ကိုယ်တိုင် စမ်းချက်
    demo = [
        {"start": 0.0, "end": 3.0, "text": "မင်းဘာလုပ်နေတာလဲ", "type": "dialogue",
         "speaker": "S1", "gender": "male"},
        {"start": 3.5, "end": 6.0, "text": "ငါမသိဘူး သွားကြည့်ရအောင်", "type": "dialogue",
         "speaker": "S2", "gender": "female"},
        {"start": 6.5, "end": 10.0, "text": "ဒီလိုနဲ့ သူတို့ ခရီး စတင် ခဲ့ကြတယ်", "type": "narration",
         "speaker": None, "gender": None},
    ]
    for s in demo:
        print(s["type"], s.get("gender"), "->", assign_voice_id(s, "narration_dubbing"))
    e, w = validate_segments(demo, "narration_dubbing")
    print("errors:", e)
    print("warnings:", w)
    print("modes:", list(MODES))
