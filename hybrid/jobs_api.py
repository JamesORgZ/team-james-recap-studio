# -*- coding: utf-8 -*-
"""
Recap Studio - VPS side: Job Queue API (skeleton)
Run on VPS:  uvicorn jobs_api:app --host 0.0.0.0 --port 8790
Env: RECAP_TOKEN = shared secret (set in VPS .env, same value on PC worker)
Jobs are stored as folders under ./jobs/<job_id>/ with job.json + files.
"""
import json
import os
import time
import uuid

from fastapi import FastAPI, File, Header, HTTPException, UploadFile

TOKEN = os.environ.get("RECAP_TOKEN", "")
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs")
os.makedirs(BASE, exist_ok=True)

app = FastAPI(title="Recap Studio Jobs")


def check(token: str):
    if not TOKEN or token != TOKEN:
        raise HTTPException(401, "bad token")


def job_path(jid):
    return os.path.join(BASE, jid)


def read_job(jid):
    p = os.path.join(job_path(jid), "job.json")
    if not os.path.exists(p):
        raise HTTPException(404, "job not found")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def write_job(jid, data):
    with open(os.path.join(job_path(jid), "job.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@app.post("/jobs")
async def create_job(payload: dict, x_token: str = Header("")):
    """VPS bot က ခေါ်တယ်: script segments နဲ့ job အသစ်, status=voice_wait"""
    check(x_token)
    jid = uuid.uuid4().hex[:12]
    os.makedirs(job_path(jid), exist_ok=True)
    job = {"id": jid, "status": "voice_wait", "created": time.time(),
           "title": payload.get("title", ""), "segments": payload.get("segments", [])}
    write_job(jid, job)
    return {"job_id": jid, "status": job["status"]}


@app.get("/jobs/next-voice")
async def next_voice(x_token: str = Header("")):
    """PC worker က poll လုပ်တယ်: အသံ စောင့်နေတဲ့ job အဟောင်းဆုံး တစ်ခု"""
    check(x_token)
    waiting = []
    for jid in os.listdir(BASE):
        try:
            j = read_job(jid)
            if j.get("status") == "voice_wait":
                waiting.append(j)
        except HTTPException:
            pass
    if not waiting:
        return {"job": None}
    waiting.sort(key=lambda j: j["created"])
    return {"job": waiting[0]}


@app.post("/jobs/{jid}/voice")
async def upload_voice(jid: str, file: UploadFile = File(...),
                       x_token: str = Header("")):
    """PC worker က voice.wav ပြန်တင်တယ် -> status=voice_done (VPS render ဆက်လုပ်)"""
    check(x_token)
    job = read_job(jid)
    dest = os.path.join(job_path(jid), "voice.wav")
    with open(dest, "wb") as f:
        f.write(await file.read())
    job["status"] = "voice_done"
    write_job(jid, job)
    return {"ok": True, "status": job["status"]}


@app.get("/jobs/{jid}")
async def get_job(jid: str, x_token: str = Header("")):
    check(x_token)
    return read_job(jid)
