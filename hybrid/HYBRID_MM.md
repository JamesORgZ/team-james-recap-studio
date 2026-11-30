# Recap Studio — Hybrid ဒီဇိုင်း (VPS + Local PC ချိတ်ဆက်ပုံ)

## အဖြေ အတိုချုံး
ရတယ်။ သော့ချက်က — **PC က VPS ဆီကို အပြင် ထွက်ခေါ်တဲ့ (outbound) ပုံစံနဲ့ ချိတ်တာ။**
အိမ် PC မှာ public IP မလို၊ router မှာ port ဖွင့်စရာ မလို၊ PC ကို အပြင်က ဘယ်သူမှ ဝင်လို့ မရဘူး။

## အလုပ်ခွဲဝေပုံ
| အဆင့် | နေရာ | ဘာလို့ |
|---|---|---|
| Telegram bot လက်ခံ (24/7) | VPS | PC ပိတ်လည်း bot အသက်ရှင် |
| Video download (yt-dlp + aria2) | VPS | 720GB disk, 24/7 |
| Whisper transcribe (small, CPU) | VPS | GPU မလို (နည်းနည်း ပိုကြာရုံ) |
| Gemini မြန်မာ script | VPS | API call ပဲ, GPU မလို |
| **Voice Clone (VoxCPM2)** | **Local PC** | **GPU လို — ဒီတစ်ဆင့်ပဲ** |
| Editor render (ffmpeg, 12 core) | VPS | CPU အလုပ် |
| MP4 + SRT → Telegram ပြန်ပို့ | VPS | bot က VPS မှာ |

## ချိတ်ဆက်ပုံ (Job Queue)
```
1. မင်း Telegram က link ပို့
2. VPS bot: download → whisper → Gemini script
   → job တစ်ခု ဖန်တီး: status = "voice_wait" (script.json သိမ်း)
3. PC မှာ run နေတဲ့ worker (pc_worker.py):
   - 30 စက္ကန့်တစ်ခါ VPS ကို မေး: "အသံ လုပ်စရာ ရှိလား?"
   - ရှိရင် script.json ဆွဲချ → VoxCPM2 နဲ့ အပိုင်းလိုက် အသံထုတ်
   - အချိန်ကိုက် ဆက်ပြီး voice.wav ကို VPS ဆီ ပြန်တင်
   → job status = "voice_done"
4. VPS: voice.wav ရတာနဲ့ editor render → MP4+SRT → Telegram ပြန်ပို့
```

## PC ပိတ်ထားရင်?
Job က "voice_wait" အဖြစ် VPS မှာ စောင့်နေမယ်။ PC ပြန်ဖွင့်ပြီး worker run တာနဲ့ အလိုအလျောက် ဆက်လုပ်မယ်။ ဘာမှ ပျောက်မသွားဘူး။

## လုံခြုံရေး
- ဆက်သွယ်မှုတိုင်းမှာ **token** (မင်း ကိုယ်တိုင် သတ်မှတ်တဲ့ လျှို့ဝှက် စကားဝှက် တစ်ခု) ပါတယ် — token မပါရင် VPS က လက်မခံဘူး
- PC ဘက်က ဘာမှ ဖွင့်မထားဘူး (outbound ပဲ) — အပြင်က PC ကို ထိုးဖောက်စရာ နေရာ မရှိဘူး
- Root password / Bot token တွေ chat ထဲ ပို့စရာ မလို — သက်ဆိုင်ရာ စက်ထဲမှာပဲ .env နဲ့ ထားတယ်

## အခြား ရွေးစရာ (နောက်မှ လိုရင်)
- **Tailscale** — VPS နဲ့ PC ကို private network တစ်ခုတည်းလို ချိတ်နည်း။ အခု ပုံစံနဲ့ ရည်ရွယ်ချက် တူတယ်၊ polling ပုံစံက စရ ပိုရိုးရှင်းလို့ အရင် ဒါနဲ့ ဆောက်မယ်။

## ဖိုင်တွေ
- `jobs_api.py` — VPS ဘက်: job queue API (FastAPI, token စစ်)
- `pc_worker.py` — PC ဘက်: poll → VoxCPM2 အသံထုတ် → ပြန်တင် (Windows မှာ run)
- နှစ်ခုလုံး skeleton အဆင့် — VPS setup SUCCESS ဖြစ်ပြီးမှ အပြည့် ချိတ်မယ်
