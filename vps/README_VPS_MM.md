# Recap Studio — VPS (IONOS, Ubuntu 24.04) Setup

## မင်း VPS spec အကဲဖြတ်ချက် (2026-11-30 screenshot)
- VPS 12-24-720: **12 vCore / RAM 24 GB / 720 GB NVMe / Ubuntu 24.04 / US data center**
- CPU/RAM/Disk — recap အလုပ်အတွက် ပိုလျှံတယ် (bot + download + script + ffmpeg render 24/7 ရတယ်)
- **GPU မပါ** (IONOS VPS တွေက CPU သီးသန့်) — VoxCPM2 voice clone က PC မှာပဲ ဆက်လုပ်ရမယ်

## ဘယ်လို ဝင်ရမလဲ
- Plesk ထဲက Terminal (သို့) PC ကနေ SSH: `ssh root@<server-ip>`
- **Root password ကို chat ထဲ မပို့ပါနဲ့** — မင်းကိုယ်တိုင် ဝင်ပြီး command တွေ paste လုပ်ရုံပဲ

## Setup လုပ်နည်း
1. ဒီ zip ထဲက ဖိုင်တွေ + အရင် V1 zip ထဲက `editor_core.py`, `app.py`, `fonts/` folder ကို VPS ရဲ့ `/root/recap/` လို folder တစ်ခုထဲ အရင် တင်ပါ (Plesk File Manager နဲ့ upload လို့ ရတယ်)
2. Terminal မှာ အဲဒီ folder ထဲ ဝင်ပြီး run ပါ:
   ```
   bash check_and_setup.sh
   ```
3. Script က spec အရင် ပြမယ် (GPU: NONE လို့ ပေါ်တာ ပုံမှန်ပဲ), လိုတာတွေ သွင်းမယ်, နောက်ဆုံး ၅ စက္ကန့် sample video render စမ်းပြီး `outputs/vps_test_out.mp4` ထွက်ရင် **SUCCESS** လို့ ပြမယ်
4. SUCCESS screenshot ပို့ပေးပါ — နောက်အဆင့် (bot + pipeline တင်တာ) ဆက်လုပ်မယ်

## နောက်ဆုံး ပုံစံ (Hybrid)
```
Telegram link → VPS (24/7): download → Whisper (CPU, small) → Gemini script
   → အသံ လိုတဲ့ အပိုင်းပဲ PC (GPU): VoxCPM2 voice clone
   → VPS: editor render (12 core) → MP4 + SRT → Telegram ပြန်ပို့
```
PC ပိတ်ထားတဲ့ အချိန် VPS က download/script အလုပ်တွေ ဆက်လုပ်နေပြီး အသံ အဆင့်ကို PC ပွင့်မှ ဆက်လုပ်လို့ ရအောင် queue နဲ့ ဆောက်မယ်။
