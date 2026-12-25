"""Pipeline server for the Remotion Studio control room (video/src/studio/Production.tsx).

Remotion Studio asks this server for the state of a production section and, when you approve
it, runs one stage of our pipeline:

    write  GLM 5.3 writes the scene from the original story; Gemini checks it; one rewrite if needed
    act    GLM 5.3 marks the acting for the section's lines, with the whole scene in view
    voice  Bulbul voices the section's lines; then the edit list is exported for Remotion

Credit safety: a paid stage runs only when its run counter in Studio is higher than the last
counter this server used for it (raise it by 1 to approve one run), only when its estimate is
under the cost cap, and never twice for the same inputs.

    .venv/bin/python tools/studio_server.py        # http://localhost:8765
"""
import hashlib
import json
import shutil
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from drama import credits, director, performance  # noqa: E402
from drama.edl import export  # noqa: E402
from drama.script import close_scene, spoken_chars, to_text, write_scene  # noqa: E402
from drama.voice import TTS_COST, render_line, uncached_chars  # noqa: E402

PROJECTS = ROOT / "out" / "studio"
PUBLIC = ROOT / "video" / "public"
SEEDS = {"postmaster": {"story": "out/postmaster_directed/story.txt", "bible": "out/postmaster_directed/bible.json",
                        "cast": "out/postmaster_excerpt/cast.json"}}
ESTIMATE = {"write": 0.40, "act": 0.08}   # writing: draft + possible rewrite (GLM 5.3); acting: one pass
LOCK = threading.Lock()


def _h(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:16]


def project_dir(name: str) -> Path:
    d = PROJECTS / name
    if not d.exists():
        if name not in SEEDS:
            raise ValueError(f"unknown project {name}")
        d.mkdir(parents=True)
        for k, src in SEEDS[name].items():
            shutil.copy(ROOT / src, d / Path(src).name)
    return d


def _load(d: Path, f: str, default=None):
    p = d / f
    return json.loads(p.read_text()) if p.exists() else default


def _save(d: Path, f: str, data) -> None:
    (d / f).write_text(json.dumps(data, ensure_ascii=False, indent=1))


def _section(scene: dict, lines: int) -> dict:
    """The first `lines` original lines of the scene (phrase splits stay together), closed cleanly."""
    out = []
    for e in scene["events"]:
        if e["type"] == "line" and e.get("orig_n", 0) > lines:
            break
        out.append(dict(e))
    events = close_scene(out)
    return {"scene": scene["scene"], "events": events, "spoken_chars": spoken_chars(events)}


def _voice_estimate(section: dict, cast: dict) -> float:
    return round(sum(uncached_chars(e["text"], cast.get(e["speaker"], cast["narrator"]), e["emotion"], e.get("perf"))
                     * TTS_COST[cast.get(e["speaker"], cast["narrator"])["model"]]
                     for e in section["events"] if e["type"] == "line"), 2)


def state(name: str, scene_n: int, lines: int, message: str = "") -> dict:
    d = project_dir(name)
    st = _load(d, "state.json", {})
    bible, cast = _load(d, "bible.json"), _load(d, "cast.json")
    who = {"narrator": "কথক"} | {c["id"]: c["name"] for c in bible["characters"]}
    keys = {"write": _h(scene_n), "act": _h(scene_n, lines, st.get("write", {}).get("key"))}
    written = _load(d, f"scene{scene_n}.json") if st.get("write", {}).get("key") == keys["write"] else None
    acted = _load(d, f"scene{scene_n}_acted_{lines}.json") if written and st.get("act", {}).get("key") == keys["act"] else None
    section = _section(acted or written, lines) if written else None
    voice_est = _voice_estimate(section, cast) if acted else None
    edl = _load(d, f"edl_{scene_n}_{lines}.json") if acted and voice_est == 0 else None
    s = credits.summary()
    show = section or {"events": []}
    return {
        "project": name, "scene": scene_n, "lines": lines, "title": bible.get("title"),
        "scene_title": next((x["title"] for x in bible["scenes"] if x["n"] == scene_n), ""),
        "stages": {
            "write": {"done": bool(written), "estimate": ESTIMATE["write"], "cost": st.get("write", {}).get("cost"),
                      "used": st.get("write", {}).get("run", 0), "ready": True,
                      "review": st.get("write", {}).get("review")},
            "act": {"done": bool(acted), "estimate": ESTIMATE["act"], "cost": st.get("act", {}).get("cost"),
                    "used": st.get("act", {}).get("run", 0), "ready": bool(written)},
            "voice": {"done": edl is not None, "estimate": voice_est, "cost": st.get("voice", {}).get("cost"),
                      "used": st.get("voice", {}).get("run", 0), "ready": bool(acted)},
        },
        "script": [{"speaker": e["speaker"], "name": who.get(e["speaker"], e["speaker"]), "emotion": e["emotion"],
                    "marks": e.get("marks", {}), "note": e.get("note", ""), "pause": e.get("pause_before", 0),
                    "text": e["text"]} for e in show["events"] if e["type"] == "line"],
        "edl": edl,
        "credits": {"remaining": round(s["remaining"], 2), "spent_today": round(s["spent_today"], 2),
                    "allowance": round(s["today_allowance"])},
        "message": message,
    }


def run(name: str, scene_n: int, lines: int, stage: str, run_no: int, cap: float) -> dict:
    with LOCK:
        d = project_dir(name)
        st = _load(d, "state.json", {})
        cur = state(name, scene_n, lines)
        info = cur["stages"][stage]
        if info["done"]:
            return state(name, scene_n, lines, f"{stage}: already done, nothing spent")
        if not info["ready"]:
            return state(name, scene_n, lines, f"{stage}: run the previous stage first")
        if run_no <= info["used"]:
            return state(name, scene_n, lines, f"{stage}: not approved (raise run{stage.title()} above {info['used']})")
        est = info["estimate"] or 0
        if est > cap:
            return state(name, scene_n, lines, f"{stage}: estimate ₹{est:.2f} is above the cap ₹{cap:.2f}")
        bible, cast, story = _load(d, "bible.json"), _load(d, "cast.json"), (d / "story.txt").read_text()
        before = credits.summary()["spent"]
        if stage == "write":
            draft = write_scene(bible, scene_n, story=story, model="glm5.3")
            review = director.review_scene(bible, scene_n, draft["events"], story)
            notes = "\n".join(review.get("problems", [])) + "\n" + review.get("notes", "")
            if review["verdict"] == "revise" or notes.strip():
                redo = write_scene(bible, scene_n, story=story, model="glm5.3", notes=notes)
                if redo["spoken_chars"] >= 0.5 * draft["spoken_chars"]:
                    draft = redo
            for k, e in enumerate([e for e in draft["events"] if e["type"] == "line"], start=1):
                e["orig_n"] = k
            _save(d, f"scene{scene_n}.json", draft)
            st["write"] = {"key": _h(scene_n), "run": run_no,
                           "review": {k: review.get(k) for k in ("fidelity", "bengali", "verdict")}}
        elif stage == "act":
            scene = _load(d, f"scene{scene_n}.json")
            marks = performance.direct(bible, scene, "", upto=lines)
            performance.apply(scene, marks)
            _save(d, f"scene{scene_n}_acted_{lines}.json", scene)
            st["act"] = {"key": _h(scene_n, lines, st["write"]["key"]), "run": run_no}
        elif stage == "voice":
            section = _section(_load(d, f"scene{scene_n}_acted_{lines}.json"), lines)
            for e in section["events"]:
                if e["type"] == "line":
                    render_line(e["text"], cast.get(e["speaker"], cast["narrator"]), e["emotion"], e.get("perf"))
            export(bible, [section], cast, PUBLIC, sub=f"studio/{name}/s{scene_n}_{lines}",
                   json_path=d / f"edl_{scene_n}_{lines}.json")
            (d / f"script_{scene_n}_{lines}.txt").write_text(to_text(section["events"]))
            st["voice"] = {"run": run_no}
        spent = round(credits.summary()["spent"] - before, 2)
        st[stage]["cost"] = spent
        _save(d, "state.json", st)
        return state(name, scene_n, lines, f"{stage}: done for ₹{spent:.2f}")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self._send(204, {})

    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        try:
            self._send(200, state(q["project"][0], int(q["scene"][0]), int(q["lines"][0])))
        except Exception as e:
            self._send(400, {"error": str(e)})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        try:
            self._send(200, run(body["project"], int(body["scene"]), int(body["lines"]), body["stage"],
                                int(body.get("run", 0)), float(body.get("cap", 0))))
        except Exception as e:
            self._send(500, {"error": f"{type(e).__name__}: {e}"})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("Pipeline server on http://localhost:8765")
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
