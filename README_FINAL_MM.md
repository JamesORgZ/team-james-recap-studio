# Team James Recap Studio — အပြည့်အစုံ (FINAL v3 · Web Editor)

## v3 အသစ် — Zippy လို တကယ့် Editor (video play ရင်း ပြင်, မြင်ရတဲ့အတိုင်း ထွက်)
run_studio.bat နှိပ်ရင် **Web Editor** ပွင့်တယ် (Gradio မဟုတ်တော့ဘူး):
- Video ကို **play ထားရင်း** ပြင်လို့ ရတယ် — စာတန်းက playhead အလိုက် လိုက် ပြောင်းတယ်
- **Blur box**: "＋ Blur box ထည့်" → box ကို video ပေါ်မှာ **ဆွဲ ရွှေ့**, အဝါ handle နဲ့ **အရွယ် ချိန်**, အများကြီး ထည့်လို့ ရ (တရုတ် စာတန်း/မျက်နှာ ကြိုက်တဲ့ နေရာ)
- **Logo / Sticker / စာသား overlay**: အားလုံး video ပေါ်မှာ **ဆွဲ ရွှေ့**လို့ ရ, sticker နဲ့ စာသားမှာ **ပြ�ျိန် (start/end)** ပါ သတ်မှတ်လို့ ရ
- Ratio/Zoom/Flip/Filter/စာတန်း အရောင်-အရွယ်-နောက်ခံ — ပြောင်းတိုင်း **ချက်ချင်း** ပေါ်တယ်
- **Export = မြင်ရတဲ့အတိုင်း အတိအကျ** (နေရာ/အရွယ် အားလုံး fraction နဲ့ မှတ်ပြီး ffmpeg မှာ ပြန် ထုတ်တာ)
- Script ဇယား + အသံ ထုတ်တာလည်း ဒီ မျက်နှာပြင်မှာပဲ
မှတ်ချက်: clip တစ်ခုချင်း speed/Freeze နဲ့ sticker animation (SUBSCRIBE→SUBSCRIBED) ကတော့ v3 မှာ မပါသေးဘူး — လိုရင် ပြောပါ, ထပ်ထည့်ပေးမယ်။

## ဘာတွေ ပါလဲ (အကုန် တစ်ခါတည်း)
Link/File → Whisper transcribe → **Gemini script (mode အလိုက်, key rotation)** →
**VoxCPM2 voice clone (segment လိုက်, အသံ လဲ)** → **Sync engine (အသံ+SRT တစ်ထပ်တည်း)** →
Editor render (ratio/zoom/blur/filter/logo/subtitle burn) → **MP4 + SRT**

Mode ၅ ခု: Real Recap / Full Story / Dubbing / Smart Dubbing / Narration + Dubbing
Dubbing mode တွေမှာ မူရင်း အသံ **လုံးဝ mute**, Narration mode တွေမှာ မူရင်း အသံ **duck (0.12)**

## Run နည်း — တစ်မျက်နှာတည်း Studio (tab ခွဲ မထားတော့ဘူး)
1. Zip ဖြည်, ဖိုင်အားလုံး folder တစ်ခုတည်း
2. အောက်က ပြင်ဆင်စရာတွေ အရင် လုပ်ပါ (တစ်ခါပဲ)
3. **run_studio.bat** double-click → browser မှာ http://127.0.0.1:7861
4. Link ထည့် (သို့) Video တင်ပြီး **Load Video** နှိပ် — ဘယ်ဘက်မှာ video ပေါ်လာမယ်
5. **✍️ Gemini Script ထုတ်** → စာသား ဇယား ပေါ်လာမယ် — ဇယားထဲမှာ စာသား/speaker/gender **တိုက်ရိုက် ပြင်လို့ ရတယ်**
6. **🔊 အသံ ထုတ်** → အောက်က player မှာ နားထောင်ကြည့်
7. Editor setting တွေ ချိန်ပြီး **▶️ Preview Video (30s)** နဲ့ အရင် ကြည့်, အဆင်ပြေရင် **🚀 Export အပြည့်**

### 🖼️ Live Preview Frame (အရေးကြီးဆုံး အသစ်)
- ဘယ်ဘက် အလယ်က ပုံက **edit လုပ်နေရင်း ချက်ချင်း** ပြပေးတာ: Ratio/Zoom/Flip/Filter/Blur/Logo/Sticker/စာတန်း အရောင်-အရွယ် တစ်ခုခု ပြောင်းတိုင်း အဲဒီ ပုံ **အလိုအလျောက် အသစ် ပြန်ထွက်**တယ် — ပြောင်းလား မပြောင်းလား ဒီမှာ တန်း မြင်ရတယ်
- **Preview အချိန် slider** ကို ရွှေ့ပြီး video ရဲ့ ကြိုက်တဲ့ နေရာက frame ကို ကြည့်လို့ ရတယ်; အဲဒီ အချိန်မှာ ပြောနေတဲ့ စာတန်းကိုပါ frame ပေါ်မှာ နမူနာ ပြပေးတယ်
- Frame က setting စမ်းဖို့; တကယ့် အရည်အသွေး အပြည့်ကို Preview Video (30s) နဲ့ စစ်ပါ

## ပြင်ဆင်စရာတွေ (တစ်ခါပဲ)
### 1) Gemini keys — အများကြီး ထည့်လို့ ရတယ်, rotation အလိုအလျောက်
- **gemini_keys.txt** ဖိုင်ထဲမှာ key တွေ **တစ်ကြောင်း တစ်ခု** ကြိုက်သလောက် ထည့်ပါ (သို့)
- `.env` ထဲမှာ `GEMINI_API_KEYS=key1,key2,key3`
- တစ်ခုမရရင် နောက်တစ်ခု လှည့်သုံးတယ်: dead key (403/402/404 စသည်) ကို ဒီ run တစ်လျှောက် ကျော်တယ်, quota (429) ဆိုရင် အဲဒီ call ပဲ ကျော်တယ်။ ဘယ် key နံပါတ် အလုပ်လုပ်သွားလဲ status မှာ ပြတယ် (key တန်ဖိုး မပြဘူး)

### 2) Voice library — `voices/` folder ထဲမှာ
- `narrator.wav` (မင်း အသံ), `male.wav`, `female.wav` — အသေးစိတ် voices/README_MM.md မှာ

### 3) VoxCPM2 worker Python — `.env` ထဲမှာ တစ်ကြောင်း
```
VOX_WORKER_PYTHON=C:\Users\James\Downloads\voxcpm2-local-dashboard\dashboard-env\Scripts\python.exe
```
(dashboard ရှိတဲ့ folder အမှန်အတိုင်း ပြင်ပါ — ဒါက VoxCPM2 model ရှိပြီးသား Python ကို ပြန်သုံးတာ, model အသစ် ပြန် မ down ရဘူး)

### 4) Whisper
run_studio.bat က ပထမအကြိမ်မှာ faster-whisper (av==18.1.0 pin နဲ့) အလိုအလျောက် သွင်းပေးတယ်

## အထွက်တွေ
- `outputs/final_recap.mp4` — စာတန်း မီးရှို့ (burn) ပြီး, logo ပါ
- `work/job_ui/recap.srt` — SRT သီးခြား
- `work/job_ui/segments.json` — script အပြည့် (နောက် ပြင်/ပြန်သုံး လို့ရ)

## ပြဿနာ တွေ့ရင်
Status မှာ ဘယ် အဆင့် မှာ ဘာကြောင့် ရပ်တာလဲ အတိအကျ ပြတယ် — အဲဒီ screenshot ပို့ပေးပါ။
ဥပမာ: key အားလုံး မရ / VOX_WORKER_PYTHON မတွေ့ / voices ထဲ reference မရှိ / whisper မရှိ
