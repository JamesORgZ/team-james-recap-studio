# TeamAlpha Recap Studio — ကိုယ်ပိုင် Movie Recap Tool (Spec v1)
ရက်စွဲ: 2026-11-30
နမူနာ: Zippy_Cut_Pro v0.30.0 (မင်း ပို့တဲ့ screen recording + screenshot ၁၃ ပုံ)

## ၁။ နမူနာထဲက အတိအကျ ထုတ်ယူထားတဲ့ feature တွေ
Zippy မှာ မင်း လက်တွေ့ သုံးနေတာတွေ:
- Project စာရင်း (ဥပမာ 《我在古代造工业帝国》 1:31:40 → Recap လုပ်ပြီး 9/9)
- Studio: မူရင်း video ကို clip ၁၃၃ ပိုင်း ပိုင်းပြီး (1 - 1/133), အထွက် 7:23
- **Clip** — အပိုင်းရွေး/ဖျက်/အစီစဉ်
- **Ratio** — မူရင်း / 9:16 / 16:9 / 1:1 / 4:5 + Video အရွယ် 80% / 100% / 120% / 150%
- **Fair Use zoom** — 30%–150% slider (မင်း 120% သုံးထား), Transition, Freeze, Flip, Zoom
- **စာတန်း (Subtitle)** — အရောင် (မင်း ပန်းရောင် ရွေးထား), font, အထူ, timing ±0.1s–0.5s ချိန်
- **အလှဆင် (Filter)** — Vivid / Cinematic / Fade / Drama / Vintage + contrast စတဲ့ slider တွေ
- **Blur** — Blur box ထည့်ပြီး မူရင်း တရုတ်စာတန်းနေရာကို ဖုံး (မင်း video အောက်ခြေမှာ သုံးထား)
- **Logo** — "MMmovierecap" စာသား, Design: Neon / Cinema / Label / Tag / Bubble, အရောင်+အရွယ်
- **Sticker** — Subscribe / Like / Bell / Follow animation sticker တွေ, အရွယ် slider
- **စာသား (Text)** — "ကြည့်ရှုသူအတွက် ကျေးဇူးတင်ပါတယ် – Subscribe လုပ်ပြီး 🔔 ကိုလည်း နှိပ်ထားပါ" လို overlay
- **Music** — နောက်ခံတီးလုံး track + volume 100%–115%
- Export ခလုတ် (မင်း recording မှာ 48:28 ကျန်တယ်လို့ ပြထား — cloud render အချိန်)

## ၂။ မင်း ထပ်ထည့်ခိုင်းတာတွေ (Zippy မှာ မပါတာ — ဒါက ငါတို့ tool ရဲ့ အားသာချက်)
1. **Auto မြန်မာ Script** — video link/file ထည့်လိုက်ရင် Whisper transcribe → Gemini က မြန်မာ recap script ကို အချိန်နဲ့တကွ အလိုအလျောက် ရေး
2. **Voice Clone တစ်ခါတည်း** — VoxCPM2 နဲ့ မင်း clone ထားတဲ့ အသံနဲ့ script ကို မြန်မာလို ပြန်ပြော (သီးခြား dashboard ဖွင့်စရာ မလို)
3. **Script ပြင်/အတည်ပြုရန် အဆင့်** — အသံမထုတ်ခင် script ကို အရင် ပြင်/စစ်နိုင်တယ် (ဒါမှ အသံ "တိတိကျ" ထွက်မယ်)

## ၃။ ငါ ထပ်ဖြည့်ပေးထားတာတွေ (မင်း မပြောပေမယ့် လိုမယ့်ဟာတွေ)
- **Bilibili downloader ချိတ်ပြီး** — ဒီနေ့ လုပ်ထားတဲ့ v12 (quality/MB အတိအကျ + thumbnail) ကို tool ထဲ တိုက်ရိုက် ထည့်၊ link paste → download → recap တန်းဖြစ်
- **Auto Blur detect (v2)** — မူရင်း စာတန်းနေရာကို အလိုအလျောက် ရှာပြီး blur box တန်း တပ် (လက်နဲ့ တစ်ခုချင်း လိုက်တပ်စရာ မလို)
- **Preset သိမ်း** — Ratio 120% zoom + Logo + Subtitle အရောင် + Sticker ကို "MMmovierecap preset" အဖြစ် သိမ်း၊ နောက် video တိုင်း တစ်ချက်နှိပ် အတူတူ ပြန်သုံး
- **Clip အလိုအလျောက် ရွေး** — Gemini script ရဲ့ အချိန်တွေအတိုင်း အရေးကြီး အပိုင်းတွေကို auto-cut (Zippy မှာ လက်နဲ့ ၁၃၃ ပိုင်း ရွေးရတာ အစားထိုး)
- **SRT သီးခြား + MP4** — နှစ်မျိုး ထုတ် (duck bot လို)
- **အလယ်မှာ ရပ်/ပြန်စ** — render ကြာရင် ရပ်ထားပြီး နောက်မှ ပြန်ဆက်နိုင်

## ၄။ Run မယ့်နေရာ — အရေးကြီး ဆုံးဖြတ်ချက်
**Local PC (RTX 3060 Ti 8GB) က အဓိက — VPS မဟုတ်ဘူး။**
- Voice Clone (VoxCPM2) နဲ့ Whisper က GPU လိုတယ်။ GPU မဲ့ VPS မှာ အသံထုတ်တာ အရမ်း နှေးမယ်/မရဘူး။
- GPU VPS က တစ်လ $100+ ကုန်မယ်၊ မင်း PC က အလကား ရပြီး သား။
- RDP မှာ GPU မရှိတာ အရင် အတည်ပြုပြီး (2026-11-06) — RDP လုံးဝ မရ။
- VPS ကို နောက်မှ Telegram bot မျက်နှာစာ (link လက်ခံ/queue) အတွက်ပဲ သုံးလို့ ရမယ်၊ render က PC မှာပဲ လုပ်။

## ၅။ Pipeline (ရှိပြီးသား အစိတ်အပိုင်းတွေ ပြန်သုံးမယ် — အသစ် အကုန် ပြန်ရေးစရာ မလို)
```
Link/File → yt-dlp download (v12 downloader, thumbnail ပါ)
  → faster-whisper (small, .venv ထဲ သွင်းပြီး — av==18.1.0 pin)
  → Gemini script (gemini_script.py, အလုပ်လုပ်တဲ့ key 13 ခု rotation)
  → [မင်း Script စစ်/ပြင်/အတည်ပြု]
  → VoxCPM2 voice clone (dashboard app.py ရဲ့ engine, load_denoiser=False)
  → ffmpeg assembly (editor_core.py):
      ratio crop + fair-use zoom/flip + blur box + filter
      + subtitle burn (မြန်မာ font) + logo text + sticker overlay + music ducking
  → MP4 + SRT output
```

## ၆။ အမှန်အတိုင်း သတိပေးချက်တွေ
- VoxCPM2 ရဲ့ မြန်မာ အသံထွက် 100% တိတိကျ မဟုတ်နိုင်ဘူး — ဒါကြောင့် script အတည်ပြုရန် အဆင့် + စာလုံးပေါင်း ပြင်ရန် နေရာ ထည့်ထားတယ်။ အသံ quality က duck ရဲ့ premium voice အောက် နည်းနည်း နိမ့်နိုင်သေးတယ်။
- 8GB VRAM က တင်း တယ် — Whisper နဲ့ VoxCPM2 ကို တစ်ပြိုင်နက် မ run ဘူး၊ အဆင့်လိုက် run မယ် (အခြား GPU app တွေ ပိတ်ထားရမယ်)။
- ၁ နာရီခွဲ video တစ်ပုဒ် recap လုပ်တာ local မှာ မိနစ် ဆယ်ဂဏန်း ကြာမယ် (Zippy cloud လို 48 မိနစ် စောင့်ရတာထက် မြန်ဖို့ များတယ်၊ ဒါပေမယ့် အတိအကျ ကြာချိန်က စမ်းပြီးမှ ပြောနိုင်မယ်)။

## ၈။ မဖြစ်မနေ လိုအပ်ချက်တွေ (James အတည်ပြု 2026-11-30 22:27)
1. **နမူနာ (Zippy) feature အကုန် ပါရမယ်** — အပိုင်း ၁ စာရင်း တစ်ခုမှ မကျန်စေရ:
   Clip, Ratio+scale, Fair Use zoom/Flip/Transition/Freeze, Subtitle styling+timing,
   Filter presets, Blur box, Logo designs, Sticker တွေ, Text overlay, Music.
2. **အသံ နဲ့ SRT ညီနေရမယ်** — sync နည်း (sync_voice.py, စမ်းပြီး):
   - အသံနဲ့ SRT ကို **segments.json တစ်ခုတည်း** ကနေ ထုတ်တယ် (သီးခြား မတွက်ဘူး)
   - အသံ segment တစ်ခုချင်းကို သူ့ start အချိန်နေရာ အတိအကျ မှာ တင်တယ်
   - အသံ ရှည်နေရင် atempo (max 1.30x) နဲ့ slot ထဲ အံဝင်အောင် လုပ်တယ်၊
     ဒီထက် ရှည်ရင် script ရှည်လွန်းကြောင်း warning ထုတ်တယ် (Gemini ကို စာတို ပြန်ရေးခိုင်းရန်)
   - အသံ တိုနေရင် တိတ်ဆိတ်မှုနဲ့ slot အပြည့် ဖြည့်တယ်
   - စမ်းသပ်ချက် (2026-11-30): segment ၃ ခု, နောက်ဆုံး end 8.0s → voice track 8.000s အတိအကျ,
     SRT cue တွေ start/end တစ်ထပ်တည်း ✅

## ၁၀။ Recap Modes (James ထပ်သတ်မှတ် 2026-11-30 22:33 — Zippy flow မျက်နှာပြင် နမူနာ)
Tool ရဲ့ flow ရွေးချယ်မှုမှာ mode ၅ ခု ပါရမယ် (modes.py မှာ config + Gemini prompt + segment စစ်ဆေးမှု ဆောက်ပြီး):
1. **Real Recap** — ဇာတ်လမ်း တစ်ခုလုံးကို third-person recap ပုံစံ အတိုချုံး ပြန်ပြော (highlight အဓိက), မူရင်း အသံ duck
2. **ဇာတ်လမ်းတစ်ခုလုံးပြော (Full Story)** — အစ-အဆုံး အပြည့်အစုံ third-person, မချုံ့, မူရင်း အသံ duck
3. **Dubbing Recap** — ဇာတ်ကောင် စကားအတိုင်း တစ်ကြောင်းချင်း ဘာသာပြန် ပြန်ပြော, **မူရင်း အသံ လုံးဝ ဖျောက် (mute)**
4. **Smart Dubbing** — Dubbing အတိုင်းပဲ + ပြောသူ gender အလိုက် clone အသံ လဲ: ယောကျာ်း→male voice, မိန်းကလေး→female voice
5. **Narration + Dubbing** — ဇာတ်ကြောင်း နေရာ narrator အသံ, စကားပြော နေရာ dialogue အသံ (gender အလိုက်), မူရင်း အသံ mute

နည်းပညာ မှတ်ချက်တွေ:
- Segment schema ကို တိုးချဲ့: {start, end, text, type: narration|dialogue, speaker, gender, voice_id}
  voice_id ကို mode ကနေ အလိုအလျောက် သတ်မှတ် (narrator / male / female) — PC worker က voice library ကနေ ရွေးထုတ်တယ်
- Dubbing mode တွေမှာ စာသား အရှည်က မူရင်း စကားပြော slot အတွင်း ဝင်ရမယ် (~၉ လုံး/စက္ကန့် စည်းမျဉ်း Gemini prompt ထဲ ထည့်ပြီး, validate_segments က စစ်တယ်) — မဟုတ်ရင် sync လွဲမယ်
- Speaker ခွဲခြင်း (diarization) + gender ခန့်မှန်းခြင်း: v1 = Gemini (transcript + စကားစပ်) + အသံ pitch စစ်; 100% မမှန်နိုင်လို့ အသံ မထုတ်ခင် segment ဇယားမှာ speaker/gender ကို လက်နဲ့ ပြင်နိုင်တဲ့ အဆင့် ပါတယ်
- **လိုအပ်ချက်: voice library ထဲမှာ အနည်းဆုံး အသံ ၃ မျိုး** — narrator (မင်း အသံ), male character, **female character (reference အသံဖိုင် သီးခြား လိုတယ်)**

## ၇။ အဆင့်လိုက် တည်ဆောက်မယ့် အစီအစဉ်
- **V1 (အခု စပြီး)** — Editor core (ffmpeg): ratio/zoom/flip/blur box/subtitle/logo/sticker/music → MP4 ထုတ်နိုင် + Gradio မျက်နှာပြင် အခြေခံ
- **V2** — Auto pipeline ချိတ်: download → whisper → Gemini script → အတည်ပြု → VoxCPM2 အသံ → V1 editor နဲ့ အလိုအလျောက် ဆက်
- **V3** — Preset သိမ်း, auto blur detect, Telegram bot နဲ့ ချိတ် (link ပို့ရင် PC က auto လုပ်ပေး)
