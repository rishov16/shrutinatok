"""Shruti Natok's web API: the pipeline as a service, for the public web app (web/, on Vercel).

    .venv/bin/uvicorn api:app --port 8000            # locally
    docker build -t shrutinatok . && docker run -p 7860:7860 --env-file .env shrutinatok   # Hugging Face Spaces

Flow: upload (or paste) a story → it is read (free for text; Sarvam Vision for PDF, Word and photos, cost
shown first) → durations are offered from its length, never over 60 minutes → it is planned into
episodes → the visitor chooses an episode → the whole company makes it (writing, casting the first time,
sound, voices, edit, final check) → the audio plays.

Public runs are paid from the owner's credits, so every paid step is capped: a visitor may spend at most
PUBLIC_VISITOR_RS a day and all visitors together PUBLIC_DAILY_RS a day. Long jobs run one at a time.
"""
import json
import os
import queue
import shutil
import threading
import time
import traceback
import uuid
from datetime import date
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from drama import credits
from drama import plan as P
from drama.chapters import split_chapters
from drama.ingest import IngestError, from_file, from_text, pdf_pages, reading_cost

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("SHRUTI_DATA", ROOT / "out" / "web"))
UPLOADS, PROJECTS = DATA / "uploads", DATA / "projects"
SPEND = DATA / "public_spend.json"
EXAMPLES = ROOT / "examples" / "catalog.json"
VISITOR_CAP = float(os.environ.get("PUBLIC_VISITOR_RS", 25))   # one ten-minute episode costs about ₹20
DAILY_CAP = float(os.environ.get("PUBLIC_DAILY_RS", 60))
MAX_MINUTES = 60
MIN_EPISODE_MINUTES = 5
MAX_EPISODES = MAX_MINUTES // MIN_EPISODE_MINUTES     # 12: every episode gets at least five minutes
CHARS_PER_DRAMA_MINUTE = 1300                          # a natural adaptation: about 13,000 characters → 10 minutes
DURATIONS = [5, 10, 15, 20, 30, 45, 60]

app = FastAPI(title="Shruti Natok API")
app.add_middleware(CORSMiddleware, allow_origins=os.environ.get("ALLOWED_ORIGINS", "*").split(","),
                   allow_methods=["*"], allow_headers=["*"])
for d in (UPLOADS, PROJECTS):
    d.mkdir(parents=True, exist_ok=True)


# ---------- spending caps ----------
_spend_lock = threading.Lock()


def _spend() -> dict:
    s = json.loads(SPEND.read_text()) if SPEND.exists() else {}
    return s.get(str(date.today()), {"total": 0.0, "visitors": {}})


def budget(visitor: str) -> dict:
    s = _spend()
    mine = s["visitors"].get(visitor, 0.0)
    return {"visitor_left": round(max(0.0, VISITOR_CAP - mine), 2), "today_left": round(max(0.0, DAILY_CAP - s["total"]), 2),
            "visitor_cap": VISITOR_CAP, "daily_cap": DAILY_CAP}


def _reserve(visitor: str, cost: float) -> None:
    with _spend_lock:
        b = budget(visitor)
        if cost > b["visitor_left"]:
            raise HTTPException(402, f"This needs about ₹{cost:.2f}; you have ₹{b['visitor_left']:.2f} left today.")
        if cost > b["today_left"]:
            raise HTTPException(402, f"Today's shared budget is used up (₹{b['today_left']:.2f} left). Please come back tomorrow.")
        _add(visitor, cost)


def _add(visitor: str, amount: float) -> None:
    all_ = json.loads(SPEND.read_text()) if SPEND.exists() else {}
    day = all_.setdefault(str(date.today()), {"total": 0.0, "visitors": {}})
    day["total"] = round(day["total"] + amount, 4)
    day["visitors"][visitor] = round(day["visitors"].get(visitor, 0.0) + amount, 4)
    SPEND.write_text(json.dumps(all_, indent=1))


# ---------- jobs: one long job at a time ----------
JOBS: dict[str, dict] = {}
_queue: queue.Queue = queue.Queue()


def _worker() -> None:
    while True:
        job_id, fn, visitor, reserved = _queue.get()
        job = JOBS[job_id]
        job.update(state="running", started=time.time())
        before = credits.summary()["remaining"]
        try:
            job["result"] = fn(lambda f, m: job.update(progress=round(float(f), 3), message=m))
            job.update(state="done", progress=1.0, message="Done")
        except Exception as e:
            traceback.print_exc()
            job.update(state="error", message=str(e)[:400])
        finally:
            spent = round(before - credits.summary()["remaining"], 4)
            with _spend_lock:   # replace the reservation with what was really spent
                _add(visitor, spent - reserved)
            job["spent"] = spent


threading.Thread(target=_worker, daemon=True).start()


def _submit(kind: str, fn, visitor: str, reserved: float = 0.0, **info) -> dict:
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {"id": job_id, "kind": kind, "state": "queued", "progress": 0.0, "message": "Waiting for its turn…",
                    "queued_behind": _queue.qsize(), **info}
    _queue.put((job_id, fn, visitor, reserved))
    return JOBS[job_id]


# ---------- durations ----------
def _durations_for(story: str) -> dict:
    chapters = split_chapters(story)
    episodes = min(len(chapters), MAX_EPISODES)
    floor = max(5, MIN_EPISODE_MINUTES * episodes)
    natural = len(story) / CHARS_PER_DRAMA_MINUTE
    options = [m for m in DURATIONS if floor <= m <= MAX_MINUTES] or [MAX_MINUTES]
    recommended = min(options, key=lambda m: abs(m - max(floor, min(MAX_MINUTES, natural))))
    return {"chars": len(story), "episodes": episodes, "chapters": len(chapters), "options": options,
            "recommended": recommended, "natural_minutes": round(natural, 1),
            "trimmed": len(chapters) > MAX_EPISODES}


# ---------- routes ----------
@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/budget")
def get_budget(x_visitor: str = Header("anon")):
    return budget(x_visitor)


@app.get("/api/examples")
def examples():
    return json.loads(EXAMPLES.read_text()) if EXAMPLES.exists() else []


@app.post("/api/upload")
async def upload(file: UploadFile | None = File(None), text: str = Form(""), x_visitor: str = Header("anon")):
    """Text is read at once (free). A PDF, Word file or photo is stored and its reading cost returned."""
    uid = uuid.uuid4().hex[:12]
    folder = UPLOADS / uid
    folder.mkdir(parents=True)
    if file is None:
        try:
            story = from_text(text)
        except IngestError as e:
            raise HTTPException(400, str(e))
        (folder / "story.txt").write_text(story)
        return {"upload": uid, "read": True, **_durations_for(story)}
    name = Path(file.filename or "story.txt").name
    path = folder / name
    with path.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    if path.suffix.lower() in (".txt", ".md"):
        try:
            story = from_text(path.read_text(encoding="utf-8"))
        except (IngestError, UnicodeDecodeError) as e:
            raise HTTPException(400, str(e))
        (folder / "story.txt").write_text(story)
        return {"upload": uid, "read": True, **_durations_for(story)}
    try:
        cost = reading_cost(path)
        pages = pdf_pages(path) if path.suffix.lower() == ".pdf" else 1
    except Exception as e:
        raise HTTPException(400, f"That file could not be opened: {e}")
    return {"upload": uid, "read": False, "reading_cost": cost, "pages": pages, "file": name}


@app.post("/api/upload/{uid}/read")
def read_upload(uid: str, x_visitor: str = Header("anon")):
    """Read a PDF, Word file or photo with Sarvam Vision (capped), then offer durations."""
    folder = UPLOADS / uid
    files = [p for p in folder.glob("*") if p.name != "story.txt"] if folder.exists() else []
    if not files:
        raise HTTPException(404, "Upload not found.")
    cost = reading_cost(files[0])
    _reserve(x_visitor, cost)

    def run(say):
        say(0.1, "Reading the pages…")
        story = from_file(files[0])
        (folder / "story.txt").write_text(story)
        return _durations_for(story)
    return _submit("read", run, x_visitor, cost, upload=uid)


@app.post("/api/projects")
def create_project(upload: str = Form(...), minutes: int = Form(...), rights: bool = Form(False), x_visitor: str = Header("anon")):
    """Plan the story into episodes and scenes (Gemini plans; no Sarvam credits)."""
    if not rights:
        raise HTTPException(400, "Please confirm the story is public domain or yours to use.")
    src = UPLOADS / upload / "story.txt"
    if not src.exists():
        raise HTTPException(404, "Read the story first.")
    story = src.read_text()
    d = _durations_for(story)
    if minutes > MAX_MINUTES or minutes not in d["options"]:
        raise HTTPException(400, f"Choose one of: {d['options']} minutes.")
    chapters = split_chapters(story)
    if len(chapters) > MAX_EPISODES:   # keep the first twelve episodes, each at least five minutes
        story = "\n\n".join(c["text"] for c in chapters[:MAX_EPISODES])
    pid = uuid.uuid4().hex[:12]
    folder = PROJECTS / pid
    cost = P.planning_cost(story)
    _reserve(x_visitor, cost)

    def run(say):
        P.plan_story(story, minutes, folder, on_progress=lambda k, n: say(0.1 + 0.85 * (k - 1) / n, f"Planning episode {k} of {n}…"))
        return {"project": pid}
    return {"project": pid, "job": _submit("plan", run, x_visitor, cost, project=pid)}


@app.get("/api/projects/{pid}")
def project(pid: str):
    folder = PROJECTS / pid
    if not (folder / "plan.json").exists():
        raise HTTPException(404, "Not planned yet.")
    plan = json.loads((folder / "plan.json").read_text())
    rows = P.sections(folder)
    eps = []
    for e in plan["episodes"]:
        ns = [r["scene"] for r in rows if r["episode"] == e["n"]]
        made = P.section_audio(folder, e["n"], ns).exists()
        eps.append({"n": e["n"], "title": e.get("title") or f"Episode {e['n']}", "minutes": e["minutes"],
                    "scenes": [{"n": r["scene"], "title": r["title"], "purpose": r["purpose"], "minutes": r["minutes"]}
                               for r in rows if r["episode"] == e["n"]],
                    "cost": None if made else P.make_cost(folder, e["n"], ns)["total"], "made": made})
    bible = json.loads((folder / "ep01" / "bible.json").read_text())
    return {"project": pid, "title": bible.get("title", ""), "author": bible.get("author", ""),
            "total_minutes": plan["total_minutes"], "episodes": eps}


@app.post("/api/projects/{pid}/episodes/{ep}/make")
def make_episode(pid: str, ep: int, x_visitor: str = Header("anon")):
    """Make a whole episode: writing, casting (the first time), sound, voices, edit, final check."""
    folder = PROJECTS / pid
    if not (folder / "plan.json").exists():
        raise HTTPException(404, "Not planned yet.")
    ns = [r["scene"] for r in P.sections(folder) if r["episode"] == ep]
    if not ns:
        raise HTTPException(404, "No such episode.")
    if P.section_audio(folder, ep, ns).exists():
        return {"made": True}
    cost = P.make_cost(folder, ep, ns)["total"]
    _reserve(x_visitor, cost)

    def run(say):
        out = P.make_section(folder, ep, ns, on_progress=say)
        return {"audio": f"/api/projects/{pid}/episodes/{ep}/audio", "file": out.name}
    return {"job": _submit("make", run, x_visitor, cost, project=pid, episode=ep, estimate=cost)}


@app.get("/api/projects/{pid}/episodes/{ep}/audio")
def episode_audio(pid: str, ep: int):
    folder = PROJECTS / pid
    ns = [r["scene"] for r in P.sections(folder) if r["episode"] == ep]
    out = P.section_audio(folder, ep, ns)
    if not out.exists():
        raise HTTPException(404, "Not made yet.")
    return FileResponse(out, media_type="audio/mpeg", filename=f"shruti-natok-episode-{ep}.mp3")


@app.get("/api/jobs/{job_id}")
def job(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404, "No such job (the server may have restarted).")
    j = dict(JOBS[job_id])
    if j["state"] == "queued":
        j["queued_behind"] = _queue.qsize()
    return j
