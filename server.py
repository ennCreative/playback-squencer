"""
Server split stem untuk Playback Sequencer.

Memisahkan 1 file lagu menjadi: Drum, Bass, Gitar, Keyboard (piano), Vocal, Lainnya
memakai model AI Demucs "htdemucs_6s" (Meta Research), lalu mengirim hasilnya
ke aplikasi web (index.html) yang juga dilayani oleh server ini.

Jalankan:  python server.py      -> buka http://localhost:8000
Variabel opsional:
  PORT=8000                 port server
  DEMUCS_MODEL=htdemucs_6s  model demucs
  DEMUCS_DEVICE=cuda|cpu    paksa perangkat (default: otomatis)
"""
import os
import re
import sys
import uuid
import shutil
import threading
import subprocess
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

HERE = Path(__file__).resolve().parent
JOBS_DIR = HERE / "jobs"
JOBS_DIR.mkdir(exist_ok=True)

MODEL = os.environ.get("DEMUCS_MODEL", "htdemucs_6s")
DEVICE = os.environ.get("DEMUCS_DEVICE", "")

# nama stem demucs -> kunci di aplikasi
STEM_MAP = {
    "drums": "drums",
    "bass": "bass",
    "guitar": "guitar",
    "piano": "keys",
    "vocals": "vocal",
    "other": "other",
}

app = FastAPI(title="Playback Sequencer - Split Server")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

jobs: dict = {}
run_lock = threading.Lock()  # satu proses split dalam satu waktu


@app.get("/")
def index():
    return FileResponse(HERE / "index.html")


@app.get("/api/health")
def health():
    gpu = False
    try:
        import torch  # noqa

        gpu = bool(torch.cuda.is_available())
    except Exception:
        pass
    return {"ok": True, "model": MODEL, "gpu": gpu}


@app.post("/api/separate")
def separate(file: UploadFile = File(...)):
    jid = uuid.uuid4().hex[:12]
    jdir = JOBS_DIR / jid
    jdir.mkdir(parents=True)
    suffix = (Path(file.filename or "song.mp3").suffix or ".mp3").lower()
    src = jdir / ("input" + suffix)
    with open(src, "wb") as f:
        shutil.copyfileobj(file.file, f)
    jobs[jid] = {
        "status": "queued",
        "progress": 0,
        "stage": "Menunggu antrean",
        "stems": {},
        "error": None,
        "name": file.filename,
    }
    threading.Thread(target=run_job, args=(jid, src, jdir), daemon=True).start()
    return {"job": jid}


def run_job(jid: str, src: Path, jdir: Path):
    job = jobs[jid]
    with run_lock:
        try:
            job.update(status="running", stage=f"Memisahkan instrumen ({MODEL})", progress=2)
            out = jdir / "out"
            cmd = [
                sys.executable, "-m", "demucs",
                "-n", MODEL,
                "--mp3", "--mp3-bitrate", "320",
                "--filename", "{stem}.{ext}",
                "-o", str(out),
                str(src),
            ]
            if DEVICE:
                cmd += ["-d", DEVICE]
            p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            buf, log = b"", []
            while True:
                chunk = p.stderr.read(128)
                if not chunk:
                    break
                buf += chunk
                parts = re.split(rb"[\r\n]", buf)
                buf = parts[-1]
                for raw in parts[:-1]:
                    line = raw.decode("utf-8", "ignore").strip()
                    if not line:
                        continue
                    log.append(line)
                    m = re.search(r"(\d+(?:\.\d+)?)%\|", line)
                    if m:
                        job["progress"] = 2 + int(float(m.group(1)) * 0.96)
                    elif "Downloading" in line:
                        job["stage"] = "Mengunduh model AI (sekali saja)"
                    elif "Separating" in line:
                        job["stage"] = f"Memisahkan instrumen ({MODEL})"
            rc = p.wait()
            if rc != 0:
                raise RuntimeError("Demucs gagal (kode %s):\n%s" % (rc, "\n".join(log[-20:])))

            stems = {}
            for f in out.rglob("*.mp3"):
                key = STEM_MAP.get(f.stem)
                if key:
                    stems[key] = f"/api/jobs/{jid}/stems/{key}"
                    job.setdefault("_files", {})[key] = str(f)
            if not stems:
                raise RuntimeError("Tidak ada file stem yang dihasilkan.\n" + "\n".join(log[-20:]))
            job.update(status="done", progress=100, stage="Selesai", stems=stems)
        except Exception as e:  # noqa
            job.update(status="error", error=str(e), stage="Gagal")


@app.get("/api/jobs/{jid}")
def job_status(jid: str):
    job = jobs.get(jid)
    if not job:
        raise HTTPException(404, "Job tidak ditemukan")
    return {k: v for k, v in job.items() if not k.startswith("_")}


@app.get("/api/jobs/{jid}/stems/{key}")
def job_stem(jid: str, key: str):
    job = jobs.get(jid)
    path = (job or {}).get("_files", {}).get(key)
    if not path or not os.path.exists(path):
        raise HTTPException(404, "Stem tidak ditemukan")
    return FileResponse(path, media_type="audio/mpeg", filename=f"{key}.mp3")


@app.delete("/api/jobs/{jid}")
def job_delete(jid: str):
    jobs.pop(jid, None)
    shutil.rmtree(JOBS_DIR / jid, ignore_errors=True)
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    print(f"\n  Playback Sequencer siap di  http://localhost:{port}\n")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
