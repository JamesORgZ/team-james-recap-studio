# -*- coding: utf-8 -*-
"""
Recap Studio - VoxCPM2 worker (PC ဘက်, voxcpm သွင်းထားတဲ့ Python နဲ့ run ရတယ်)
Usage: python vox_worker.py segments.json voices_dir out_dir
- Model ကို တစ်ခါပဲ load လုပ်ပြီး segment အားလုံးကို ဆက်တိုက် ထုတ်တယ်
  (segment တစ်ခုချင်း exe ခေါ်တာထက် အများကြီး မြန်တယ်)
- Segment တစ်ခုချင်းအတွက် voices/<voice_id>.wav (သို့ .mp3/.m4a) reference ကို သုံးတယ်
- အထွက်: out_dir/seg_000.wav, seg_001.wav, ...
- load_denoiser=False (dashboard v4 fix အတိုင်း - PyTorch 2.5.1 နဲ့ ရအောင်)
"""
import json
import os
import sys

CFG = float(os.environ.get("VOX_CFG", "2.0"))
TIMESTEPS = int(os.environ.get("VOX_TIMESTEPS", "10"))


def find_ref(voices_dir, voice_id):
    for ext in (".wav", ".mp3", ".m4a", ".flac"):
        p = os.path.join(voices_dir, voice_id + ext)
        if os.path.isfile(p):
            return p
    return None


def main():
    if len(sys.argv) != 4:
        print("usage: vox_worker.py segments.json voices_dir out_dir")
        return 2
    seg_path, voices_dir, out_dir = sys.argv[1:4]
    os.makedirs(out_dir, exist_ok=True)
    with open(seg_path, encoding="utf-8") as f:
        segments = json.load(f)

    import numpy as np
    import soundfile as sf
    import voxcpm as _voxcpm_pkg
    from voxcpm import VoxCPM

    print(f"[vox] voxcpm package version: {getattr(_voxcpm_pkg, '__version__', '?')}",
          flush=True)
    print("[vox] Loading VoxCPM2 (openbmb/VoxCPM2 - latest model, load_denoiser=False)...",
          flush=True)
    model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
    try:
        sr = int(model.tts_model.sample_rate)
    except Exception:
        sr = 48000
    print(f"[vox] Model ready, sample_rate={sr}", flush=True)

    missing = []
    for i, seg in enumerate(segments):
        print(f"PROGRESS {i}/{len(segments)}", flush=True)
        vid = seg.get("voice_id", "narrator")
        ref = find_ref(voices_dir, vid)
        if not ref:
            missing.append(vid)
            print(f"[vox] ({i + 1}/{len(segments)}) voice '{vid}' reference မရှိပါ - ကျော်မယ်",
                  flush=True)
            continue
        out = os.path.join(out_dir, f"seg_{i:03d}.wav")
        if os.path.isfile(out):
            print(f"[vox] ({i + 1}/{len(segments)}) ရှိပြီးသား, ကျော်", flush=True)
            continue
        # Ultimate Cloning: voices/<voice_id>.txt (reference ရဲ့ အတိအကျ စာသား) ရှိရင်
        # prompt အနေနဲ့ ပါ သုံးတယ် - clone သစ္စာရှိမှု အကောင်းဆုံး ရတယ်
        kwargs = dict(text=seg["text"], reference_wav_path=ref,
                      cfg_value=CFG, inference_timesteps=TIMESTEPS)
        txt_path = os.path.splitext(ref)[0] + ".txt"
        if os.path.isfile(txt_path):
            try:
                prompt_text = open(txt_path, encoding="utf-8").read().strip()
                if prompt_text:
                    kwargs.update(prompt_wav_path=ref, prompt_text=prompt_text)
                    print(f"[vox] ({i + 1}/{len(segments)}) Ultimate Cloning "
                          f"(transcript ပါတယ်)", flush=True)
            except Exception:
                pass
        try:
            wav = model.generate(**kwargs)
        except TypeError:
            kwargs.pop("prompt_wav_path", None)
            kwargs.pop("prompt_text", None)
            wav = model.generate(**kwargs)
        wav = np.asarray(wav, dtype=np.float32).reshape(-1)
        sf.write(out, wav, sr)
        print(f"[vox] ({i + 1}/{len(segments)}) {vid}: {len(wav) / sr:.1f}s -> {out}",
              flush=True)
    if missing:
        print(f"[vox][FAIL] reference မရှိတဲ့ အသံ: {sorted(set(missing))} "
              f"- voices folder ထဲမှာ <name>.wav ထည့်ပါ")
        return 1
    print("[vox] DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
