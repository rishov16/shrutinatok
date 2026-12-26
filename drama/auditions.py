"""Auditions: every story gets its cast the way a radio-drama company would cast it. Gemini is the
casting director, and it works the way a real one does: it listens, then calls voices back with notes.

1. lines()         GLM 5.3 writes one short audition line per role (narrator included), in character
2. shortlist()     candidates per role: Sarvam's native Bengali voices first (with pitch variants for
                   age), then the best-rated general voices of the right gender
3. record()        every candidate reads its role's line (cached; re-runs are free)
4. cast_session()  Gemini listens to every take and scores it. Where no take is right yet, it calls a
                   Sarvam voice back with new settings (pitch, pace, expressiveness, or another voice),
                   hears the new takes next to the best so far, and repeats for a few rounds
5. assign()        the best overall cast: one voice per role, the narrator never shares a character's voice

estimate() gives the cost of the first hearing; callbacks are capped by a budget the caller sets.
"""
import itertools
import json
from pathlib import Path

from . import gemini
from .director import load_catalog
from .llm import _extract_json, chat
from .voice import BN_V4, TTS_COST, render_line, uncached_chars

AUDITION_PERF = {"pace": 0.95, "loudness": 1.0, "temperature": 0.75}
TAKES_PER_ROLE = 4

# Native Bengali voices and the variants worth hearing for each kind of role.
NATIVE = {
    ("male", "young"): [("arnab_bn_conversation", -0.12), ("arnab_bn_conversation", 0.0), ("bimal_bn_suspense", 0.05)],
    ("male", "adult"): [("arnab_bn_conversation", -0.12), ("bimal_bn_suspense", 0.0)],
    ("male", "middle_aged"): [("bimal_bn_suspense", 0.0), ("arnab_bn_conversation", -0.15)],
    ("male", "elderly"): [("bimal_bn_suspense", -0.05), ("arnab_bn_conversation", -0.18)],
    ("male", "child"): [("arnab_bn_conversation", 0.08), ("arnab_bn_conversation", 0.0)],
    ("female", "child"): [("roopa_bn_conversational", 0.15), ("roopa_bn_conversational", 0.08)],
    ("female", "young"): [("roopa_bn_conversational", 0.05), ("roopa_bn_conversational", 0.0)],
    ("female", "adult"): [("roopa_bn_conversational", 0.0)],
    ("female", "middle_aged"): [("roopa_bn_conversational", -0.05)],
    ("female", "elderly"): [("roopa_bn_conversational", -0.1)],
}
AGE_WORDS = {"child": ("child", "teen"), "young": ("young adult", "teen"), "adult": ("adult", "young adult"),
             "middle_aged": ("middle-aged", "adult"), "elderly": ("elderly", "middle-aged")}

LINES_PROMPT = """You are casting a Bengali radio drama. For every role below, write ONE audition line \
(at most 90 characters) that this character would really say in the story: natural spoken (chalit) \
Bengali, true to their age, personality and the story's period, showing their typical feeling. Use a \
line from the original story where the character speaks, if there is a good one. For the narrator, \
write one atmospheric narration sentence in the story's tone (third person).
Return ONLY JSON: {"<role id>": "<line>", ...}"""

LISTEN_PROMPT = """You are the casting director of a Bengali radio-drama company, in the middle of \
auditions. Above are takes: each is labelled with its ROLE, its TAKE id and the settings it was recorded \
with, and reads that role's audition line. Listen to every take and score how well it fits ITS role (1-10):
- fit: does it sound like this character (gender, age, personality, the way the brief says they should sound)?
- natural: does it sound like a human actor (not thin, squeaky, robotic, choppy)?
- bengali: does it sound native and fluent in Bengali?
CALLBACK_RULES
ROLES:
ROLES_JSON
Return ONLY JSON: {"scores": {"<take id>": {"fit": 0, "natural": 0, "bengali": 0}},
 "notes": {"<role id>": "one sentence on the best take so far"},
 "callbacks": [{"role": "<role id>", "voice": "<voice id>", "pitch": 0.0, "pace": 1.0, "expressiveness": 0.0, "why": "..."}]}"""

CALLBACK_RULES = """
You can call Sarvam voices back. For a role where no take is right yet (the best fit is below 8, or you \
hear something a setting would fix), ask for up to N new takes. A callback names a voice from VOICES \
(the same voice again, or another) and the settings to record it with:
- pitch: -0.30 to +0.30 (0 is the voice's natural pitch; lower sounds older and heavier, higher younger and lighter)
- pace: 0.85 to 1.15 (1 is the voice's natural pace)
- expressiveness: -0.20 to +0.20 (more is livelier and more varied; less is steadier)
Change only what you can hear needs changing, and say why in a few words. Never ask for a take that is \
already there. If every role has a take you would cast, ask for nothing.
VOICES:
VOICES_JSON"""
FINAL_HEARING = "\nThis is the final hearing: score the takes and return an empty callbacks list."

LEVERS = {"pitch": (-0.3, 0.3, 0.0), "pace": (0.85, 1.15, 1.0), "expressiveness": (-0.2, 0.2, 0.0)}
CALLBACKS_PER_ROLE = 2
ROUNDS = 2                 # callback rounds after the first hearing
GENERAL_VOICES = 4         # general voices of each gender Gemini may call, besides the native ones


def roles(bibles: list[dict]) -> list[dict]:
    """The narrator plus every character across the story's episodes (first appearance wins)."""
    out, seen = [{"id": "narrator", "name": "কথক", "gender": "male", "age_group": "adult", "importance": "lead",
                  "voice": "clear, warm, steady storyteller; outside the story"}], {"narrator"}
    for b in bibles:
        for c in b["characters"]:
            if c["id"] not in seen:
                seen.add(c["id"])
                out.append(c)
    return out


def lines(bibles: list[dict], story_excerpt: str = "") -> dict:
    b0 = bibles[0]
    brief = [{k: r.get(k) for k in ("id", "name", "gender", "age_group", "personality", "voice")} for r in roles(bibles)]
    user = (f"{LINES_PROMPT}\n\nSTORY: {b0.get('title')} ({b0.get('genre')}; {b0.get('tone')}; {b0.get('period')})\n"
            f"{b0.get('synopsis', '')}\n\nROLES:\n{json.dumps(brief, ensure_ascii=False, indent=1)}\n\n"
            + (f"FROM THE ORIGINAL:\n{story_excerpt[:6000]}" if story_excerpt else ""))
    text, _ = chat("glm5.3", "You are a meticulous Bengali radio-drama casting director.", user,
                   thinking="light", temperature=0.4, note="auditions: lines", timeout=180)
    got = _extract_json(text)
    return {r["id"]: str(got.get(r["id"]) or "").strip()[:120] for r in roles(bibles)}


def _general(role: dict, catalog: dict, n: int) -> list[tuple[str, float]]:
    """Best-rated general voices of the role's gender and age, by what Gemini heard of them."""
    want = AGE_WORDS.get(role.get("age_group", "adult"), ("adult",))
    pool = []
    for spk, v in catalog.items():
        h = v.get("listened") or {}
        if spk in BN_V4 or (h.get("gender") or v.get("gender")) != role.get("gender"):
            continue
        age_ok = any(w in str(h.get("age", "")).lower() for w in want)
        pool.append(((h.get("bengali") or 0) + (h.get("natural") or 0) + (1 if age_ok else 0), spk))
    pool.sort(reverse=True)
    return [(spk, 0.0) for _, spk in pool[:n]]


def _take(role: str, spk: str, pitch: float = 0.0, pace: float = 1.0, expr: float = 0.0, **extra) -> dict:
    tid = f"{role}:{spk}{'' if pitch == 0 else f'{pitch:+.2f}'}"
    tid += ("" if pace == 1.0 else f" pace {pace:.2f}") + ("" if expr == 0 else f" expr {expr:+.2f}")
    return {"take": tid, "role": role, "model": "bulbul:v4-flash" if spk in BN_V4 else "bulbul:v3",
            "speaker": spk, "pitch": pitch, "pace": pace, "expressiveness": expr, **extra}


def voices(catalog: dict) -> list[dict]:
    """The voices Gemini may call back: the native Bengali personas and the best general voices."""
    def sounds(spk):
        h = catalog.get(spk, {}).get("listened") or {}
        return h.get("timbre") or catalog.get(spk, {}).get("sarvam_notes", "")[:120]
    out = [{"voice": s, "gender": "male" if s != "roopa_bn_conversational" else "female",
            "kind": "native Bengali persona", "sounds": sounds(s)} for s in BN_V4]
    for g in ("male", "female"):
        out += [{"voice": s, "gender": g, "kind": "general voice", "sounds": sounds(s)}
                for s, _ in _general({"gender": g, "age_group": "adult"}, catalog, GENERAL_VOICES)]
    return out


def shortlist(role: dict, catalog: dict) -> list[dict]:
    if role["id"] == "narrator":
        native = [("bimal_bn_suspense", 0.0), ("arnab_bn_conversation", -0.12)]
        general = _general({"gender": "male", "age_group": "adult"}, catalog, 1) + \
            _general({"gender": "female", "age_group": "adult"}, catalog, 1)
    else:
        native = NATIVE.get((role.get("gender"), role.get("age_group", "adult")), [])
        general = _general(role, catalog, TAKES_PER_ROLE)
    return [_take(role["id"], spk, pitch, round=1) for spk, pitch in (native + general)[:TAKES_PER_ROLE]]


def _voice(t: dict) -> dict:
    v = {"model": t["model"], "speaker": t["speaker"], "pace": t.get("pace", 1.0), "pitch": t["pitch"]}
    if t.get("expressiveness"):
        v["expressiveness"] = t["expressiveness"]
    return v


def estimate(takes: list[dict], audition_lines: dict) -> float:
    return round(sum(uncached_chars(audition_lines[t["role"]], _voice(t), "neutral", AUDITION_PERF) * TTS_COST[t["model"]]
                     for t in takes if audition_lines.get(t["role"])), 2)


def record(takes: list[dict], audition_lines: dict) -> dict:
    clips = {}
    for t in takes:
        line = audition_lines.get(t["role"])
        if line:
            clips[t["take"]] = render_line(line, _voice(t), "neutral", AUDITION_PERF)[0]
    return clips


def listen(role_list: list[dict], takes: list[dict], clips: dict, audition_lines: dict, voice_list: list[dict],
           callbacks: int) -> dict:
    """One hearing: Gemini scores the takes and (unless callbacks is 0) asks for callbacks."""
    brief = [{"role": r["id"], "name": r.get("name"), "gender": r.get("gender"), "age": r.get("age_group"),
              "personality": r.get("personality", ""), "should sound": r.get("voice", ""),
              "line": audition_lines.get(r["id"])} for r in role_list]
    audio = [(f"ROLE: {t['role']} · TAKE: {t['take']} · voice {t['speaker']}, pitch {t['pitch']:+.2f}, "
              f"pace {t.get('pace', 1.0):.2f}, expressiveness {t.get('expressiveness', 0.0):+.2f}", Path(clips[t["take"]]))
             for t in takes if t["take"] in clips]
    rules = (CALLBACK_RULES.replace("up to N", f"up to {callbacks}")
             .replace("VOICES_JSON", json.dumps(voice_list, ensure_ascii=False, indent=1))) if callbacks else FINAL_HEARING
    prompt = (LISTEN_PROMPT.replace("CALLBACK_RULES", rules)
              .replace("ROLES_JSON", json.dumps(brief, ensure_ascii=False, indent=1)))
    return gemini.ask(prompt, audio, temperature=0.2)


def _callbacks(asked: list, role_list: list[dict], voice_list: list[dict], existing: set) -> list[dict]:
    """Gemini's callbacks, checked: known roles and voices, settings within range, no repeats."""
    ok_roles, ok_voices = {r["id"] for r in role_list}, {v["voice"] for v in voice_list}
    out, per_role = [], {}
    for c in asked if isinstance(asked, list) else []:
        role, spk = c.get("role"), c.get("voice")
        if role not in ok_roles or spk not in ok_voices or per_role.get(role, 0) >= CALLBACKS_PER_ROLE:
            continue
        lv = {}
        for k, (lo, hi, default) in LEVERS.items():
            try:
                lv[k] = round(min(hi, max(lo, float(c.get(k, default)))), 2)
            except (TypeError, ValueError):
                lv[k] = default
        t = _take(role, spk, lv["pitch"], lv["pace"], lv["expressiveness"], why=str(c.get("why", ""))[:200])
        if t["take"] in existing:
            continue
        existing.add(t["take"])
        per_role[role] = per_role.get(role, 0) + 1
        out.append(t)
    return out


WEIGHT = {"lead": 1.3, "narrator": 1.1, "supporting": 1.0, "minor": 0.8}


def assign(role_list: list[dict], takes: list[dict], scores: dict) -> dict:
    """Best weighted total with one voice per role (pitch variants share a voice). Lead characters
    weigh most, then the narrator, then supporting and minor roles."""
    weight = {r["id"]: WEIGHT["narrator"] if r["id"] == "narrator" else WEIGHT.get(r.get("importance"), 1.0)
              for r in role_list}

    def score(t):
        s = scores.get(t["take"], {})
        return weight[t["role"]] * (2 * (s.get("fit") or 0) + (s.get("natural") or 0) + (s.get("bengali") or 0))
    options = {r["id"]: sorted([t for t in takes if t["role"] == r["id"]], key=score, reverse=True)[:3] for r in role_list}
    order = [r["id"] for r in role_list if options[r["id"]]]
    best, best_total = None, -1
    for combo in itertools.product(*(options[r] for r in order)):
        if len({t["speaker"] for t in combo}) < len(combo):
            continue
        total = sum(score(t) for t in combo)
        if total > best_total:
            best, best_total = combo, total
    if best is None:  # fewer voices than roles: allow sharing, but never with the narrator
        best = tuple(options[r][0] for r in order)
    return {t["role"]: t for t in best}


# ---------- the audition packet: any casting director can decide ----------
PACKET = "auditions"


def _save(t: dict, clip: Path, pkt: Path) -> None:
    import shutil
    name = t["take"].split(":", 1)[1]
    for a, b in ((" +", "_up"), (" -", "_down"), ("+", "_up"), ("-", "_down"), (" ", "_")):
        name = name.replace(a, b)
    f = pkt / t["role"] / f"{name}.wav"
    f.parent.mkdir(exist_ok=True)
    shutil.copy(clip, f)
    t["file"] = str(f.relative_to(pkt))


def _write_packet(pkt: Path, manifest: dict) -> None:
    (pkt / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    (pkt / "README.md").write_text(_instructions(manifest), encoding="utf-8")
    (pkt / "index.html").write_text(_listening_page(manifest), encoding="utf-8")


def prepare(bibles: list[dict], story_excerpt: str, out_dir: Path, audition_lines: dict | None = None) -> dict:
    """Record the first round of takes and write the audition packet (auditions/): the takes as WAV
    files grouped by role, manifest.json (roles, lines, takes) and a listening page."""
    pkt = out_dir / PACKET
    pkt.mkdir(parents=True, exist_ok=True)
    role_list = roles(bibles)
    audition_lines = audition_lines or lines(bibles, story_excerpt)
    takes = [t for r in role_list for t in shortlist(r, load_catalog())]
    clips = record(takes, audition_lines)
    for t in takes:
        if t["take"] in clips:
            _save(t, clips[t["take"]], pkt)
    manifest = {"roles": [{k: r.get(k) for k in ("id", "name", "gender", "age_group", "importance", "personality", "voice")}
                          for r in role_list],
                "lines": audition_lines, "takes": [t for t in takes if "file" in t], "session": []}
    _write_packet(pkt, manifest)
    return manifest


def cast_session(out_dir: Path, rounds: int = ROUNDS, budget: float = 1.0, say=print) -> dict:
    """Gemini directs the auditions. Each round it hears the new takes next to the best take so far for
    each role, scores them, and calls voices back with new settings; the callbacks are recorded and
    heard in the next round. It stops when Gemini asks for nothing, after `rounds` callback rounds, or
    when the callbacks would go over `budget` (₹). Returns the verdict: cast, scores, notes, session."""
    pkt = out_dir / PACKET
    m = json.loads((pkt / "manifest.json").read_text())
    role_list, voice_list = m["roles"], voices(load_catalog())
    clips = {t["take"]: pkt / t["file"] for t in m["takes"]}
    scores, notes, spent, session = {}, {}, 0.0, []
    new = list(m["takes"])
    for rnd in range(rounds + 1):
        final = rnd == rounds
        best = assign(role_list, m["takes"], scores) if scores else {}
        hearing = new + [t for t in best.values() if t not in new]
        say(f"Round {rnd + 1}: Gemini hears {len(hearing)} takes")
        verdict = listen(role_list, hearing, clips, m["lines"], voice_list, 0 if final else CALLBACKS_PER_ROLE)
        scores.update({k: v for k, v in (verdict.get("scores") or {}).items() if k in clips})
        notes.update(verdict.get("notes") or {})
        asks = [] if final else _callbacks(verdict.get("callbacks"), role_list, voice_list, set(clips))
        affordable = []
        for t in asks:
            cost = estimate([t], m["lines"])
            if spent + cost <= budget:
                affordable.append(t)
                spent += cost
        session.append({"round": rnd + 1, "heard": [t["take"] for t in hearing],
                        "callbacks": [{"take": t["take"], "why": t["why"]} for t in affordable],
                        "skipped_for_budget": [t["take"] for t in asks if t not in affordable]})
        if not affordable:
            break
        for t in affordable:
            say(f"  callback · {t['take']} · {t['why']}")
        got = record(affordable, m["lines"])
        new = []
        for t in affordable:
            if t["take"] in got:
                t["round"] = rnd + 2
                _save(t, got[t["take"]], pkt)
                clips[t["take"]] = pkt / t["file"]
                m["takes"].append(t)
                new.append(t)
        m["session"] = session
        _write_packet(pkt, m)
        if not new:
            break
    m["session"] = session
    _write_packet(pkt, m)
    chosen = assign(role_list, m["takes"], scores)
    return {"cast": {role: t["take"] for role, t in chosen.items()}, "notes": notes, "scores": scores,
            "session": session, "callback_cost": round(spent, 2)}


def _instructions(m: dict) -> str:
    rows = "\n".join(f"- `{r['id']}` ({r.get('name')}): {r.get('gender')}, {r.get('age_group')}; {r.get('voice', '')}"
                      for r in m["roles"])
    return f"""# Auditions

Each folder holds the takes for one role, all reading that role's line (see manifest.json); open
index.html to listen. Gemini, the casting director, listens to every take, calls voices back with new
settings where no take is right yet, and chooses one per role: one voice per role, and the narrator
never shares a voice with a character. The rounds are in manifest.json ("session"); the result is in
../auditions.json and ../cast.json.

Roles:
{rows}
"""


PAGE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500&family=Figtree:wght@400;500&family=DM+Mono&family=Anek+Bangla:wght@400;500&family=Hind+Siliguri&display=swap');
body{font:16px/1.55 Figtree,'Hind Siliguri',system-ui,sans-serif;background:#fcfcfc;color:#1f1f1f;margin:0}
.hero{position:relative;text-align:center;padding:64px 16px 28px;overflow:hidden}
.hero:before{content:"";position:absolute;left:50%;top:-300px;width:760px;height:520px;transform:translateX(-50%);border-radius:50%;
  filter:blur(28px);background:radial-gradient(circle,#f9730c 0%,#f9730c 26%,#ffb053 38%,#bed2ff 52%,#e8effc 62%,rgba(252,252,252,0) 72%)}
.hero>*{position:relative}
.eyebrow{font-family:'DM Mono',monospace;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#212191}
h1{font-family:'Instrument Sans',sans-serif;font-weight:400;font-size:48px;letter-spacing:-.025em;margin:14px 0 6px}
h2{font-family:'Anek Bangla','Instrument Sans',sans-serif;font-weight:500;font-size:26px;margin:0}
main{max-width:920px;margin:0 auto;padding:0 20px 64px}
.role{background:#fff;border:1px solid #e6e6e6;border-radius:24px;padding:24px 28px;margin:18px 0;box-shadow:0 10px 40px rgba(20,20,60,.05)}
.brief{color:#666;margin:4px 0}.line{font-family:'Hind Siliguri',sans-serif;font-size:19px;color:#3d3d3d;margin:10px 0 14px}
.take{display:flex;align-items:center;gap:14px;flex-wrap:wrap;padding:10px 14px;border:1px solid #e6e6e6;border-radius:16px;margin:8px 0;background:#f5f5f5}
.take.cast{background:#fafcff;border-color:#a7c0f1}
.take code{font-family:'DM Mono',monospace;font-size:13px;flex:1;min-width:220px}
.tag{font-family:'DM Mono',monospace;font-size:11px;letter-spacing:.1em;text-transform:uppercase;border-radius:999px;padding:3px 10px;
  background:#e8effc;color:#212191}
.why{width:100%;font-size:14px;color:#3333cc}
audio{height:36px}
.rounds{background:#fff;border:1px solid #e6e6e6;border-radius:24px;padding:20px 28px;margin:18px 0}
.rounds li{margin:6px 0}
footer{text-align:center;color:#666;font-size:13px;margin-top:28px}
"""


def _listening_page(m: dict) -> str:
    import html
    e = html.escape
    chosen = set((m.get("chosen") or {}).values())
    blocks = []
    for r in m["roles"]:
        takes = [t for t in m["takes"] if t["role"] == r["id"]]
        items = []
        for t in takes:
            tags = ("<span class=tag>cast</span>" if t["take"] in chosen else "") + \
                (f"<span class=tag>callback · round {t['round']}</span>" if t.get("round", 1) > 1 else "")
            why = f"<div class=why>Gemini: “{e(t['why'])}”</div>" if t.get("why") else ""
            items.append(f"<div class='take{' cast' if t['take'] in chosen else ''}'><code>{e(t['take'].split(':', 1)[1])}</code>"
                         f"{tags}<audio controls preload=none src='{e(t['file'])}'></audio>{why}</div>")
        blocks.append(f"<section class=role><h2>{e(str(r.get('name')))}</h2>"
                      f"<div class=brief>{e(r['id'])} · {e(str(r.get('voice', '')))}</div>"
                      f"<div class=line>{e(m['lines'].get(r['id'], ''))}</div>{''.join(items)}</section>")
    rounds = "".join(f"<li>Round {s['round']}: heard {len(s['heard'])} takes; "
                     + (f"called back {len(s['callbacks'])}" if s["callbacks"] else "asked for nothing more") + "</li>"
                     for s in m.get("session") or [])
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>Auditions · Shruti Natok</title><style>{PAGE_CSS}</style>"
            "<div class=hero><div class=eyebrow>Shruti Natok · auditions</div><h1>Every take, by role</h1>"
            "<p>Gemini, the casting director, listened to each take and called voices back with notes.</p></div><main>"
            + (f"<div class=rounds><div class=eyebrow>The casting session</div><ol>{rounds}</ol></div>" if rounds else "")
            + "".join(blocks) + "<footer>Voices: Sarvam Bulbul · powered by Sarvam AI</footer></main>")


def apply_verdict(out_dir: Path, verdict: dict, by: str) -> tuple[dict, dict]:
    """Check the casting decision and turn it into the cast. Raises ValueError with a clear message."""
    m = json.loads((out_dir / PACKET / "manifest.json").read_text())
    takes = {t["take"]: t for t in m["takes"]}
    chosen = verdict.get("cast") or {}
    missing = [r["id"] for r in m["roles"] if r["id"] not in chosen]
    unknown = [v for v in chosen.values() if v not in takes]
    if missing or unknown:
        raise ValueError(f"verdict incomplete: missing roles {missing}, unknown takes {unknown}")
    if any(takes[v]["role"] != role for role, v in chosen.items()):
        raise ValueError("a take was chosen for a role it did not audition for")
    speakers = [takes[v]["speaker"] for v in chosen.values()]
    if len(set(speakers)) < len(speakers):
        dup = sorted({s for s in speakers if speakers.count(s) > 1})
        if takes[chosen["narrator"]]["speaker"] in dup:
            raise ValueError(f"the narrator shares a voice with a character: {dup}")
        raise ValueError(f"one voice was chosen for several roles: {dup}")
    cast = {role: _voice(takes[v]) for role, v in chosen.items()}
    report = {"lines": m["lines"], "takes": m["takes"], "scores": verdict.get("scores", {}),
              "notes": verdict.get("notes", {}), "chosen": chosen, "session": verdict.get("session", []),
              "callback_cost": verdict.get("callback_cost", 0.0), "by": by}
    (out_dir / "auditions.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    m["chosen"] = chosen
    _write_packet(out_dir / PACKET, m)
    return cast, report


def hold(bibles: list[dict], story_excerpt: str, out_dir: Path, audition_lines: dict | None = None,
         budget: float = 1.0, say=print) -> tuple[dict, dict]:
    """Record the first round, let Gemini direct the callbacks and cast, and check the result."""
    prepare(bibles, story_excerpt, out_dir, audition_lines)
    return apply_verdict(out_dir, cast_session(out_dir, budget=budget, say=say), by=f"Gemini ({gemini.model()})")
