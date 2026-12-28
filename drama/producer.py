"""The producer's final check: an agent (Gemini) that listens to the finished section and sends notes.

It hears the mixed section as an audience would, with the timeline beside it (every line L1, L2…
and every sound cue C1, C2… with its time), and addresses each note to the agent who can fix it:
- the sound director: change a cue's level, swap its sound, remove it, or add one;
- the editor: change the pause before a line;
- the voice: a retake of a line with new acting (pace, loudness, expressiveness, emotion);
- the narrator: when a character's voice cannot carry the feeling a moment needs, the narrator (Bimal)
  tells that moment instead; the character's line is replaced by a narration line.
The notes become edits to the scenes (the shared score). The section is then edited again in
Remotion, which is free; only retakes are voiced again, within a small budget.
"""
from pathlib import Path

from . import directions as d
from . import gemini
from . import sound
from .voice import TTS_COST, uncached_chars

RETAKE_BUDGET = 0.50   # ₹ per section for retakes and narration lines the final check asks for
REFERENCE = True       # compare the Bengali with expressive Hindi and Odia references (drama/reference.py)
MEASURED_TRIES = 2     # re-voicings the measured pass may try for a line before it is left to the narrator

REFERENCE_RULES = """
YOU ALSO HAVE A REFERENCE. Before the finished section you heard THE EXPRESSIVE REFERENCE: the same lines
in Hindi, a language close to Bengali, told by an expressive storyteller and numbered like the timeline (its
transcript is below). The Bengali voices are often less expressive. Use the reference to hear the feeling each
line should carry, then listen to the Bengali line and compare. Wherever the Bengali falls short of the
feeling in the reference (flatter, colder, the wrong emotion, no lift where the reference lifts), give the
Bengali voice exact new settings with a "voice" note: the emotion, and the pace, loudness and
expressiveness that bring it closer to the reference. If the Bengali voice cannot reach that feeling at
all, hand the line to the narrator with a "narrator" note. Do not copy the English words: the reference
is for feeling, not wording. Check the characters' lines carefully, one by one.
THE REFERENCE TRANSCRIPT:
{{REFERENCE}}
{{MEASURED}}"""

MEASURED_RULES = """
MEASUREMENTS. Code has already measured every line against the Hindi and Odia references (pitch range,
loudness and its variation, speaking rate, the pitch movement at the end), each line compared with its
own speaker's usual delivery, and has re-voiced the lines whose shape was flat or overdone. The numbers
cannot tell WHICH feeling a line carries, or hear a voice's quality, mispronunciations or the mix: that
is your part. Lines the code could not bring close to the references are good candidates for the
narrator.
{{TABLE}}
"""
MAX_NARRATION = 300    # characters in a narration line that replaces a character's line
FIX_ROUNDS = 2
MAX_NOTES = 8

FINAL_PROMPT = """You are the producer of a Bengali radio-drama company, doing the final check before \
broadcast. Above is the finished section. Listen to all of it as the audience will, with the timeline \
below, and judge:
- the mix: can every line be heard clearly over the music and sound? Is any music too loud, too \
quiet, wrong for the moment, or ending badly? Does any sound feel out of place, or is one missing \
where the action clearly makes a sound?
- the pacing: does any line come too soon or leave a silence too long?
- the acting: does any line sound flat, wrong in feeling or unnatural for the moment?
Only note what a listener would really notice; if it is ready, say so. At most {{MAX}} notes, most \
important first. Address each note to who can fix it:
- {"to": "sound", "cue": "C3", "change": "level", "level": "bed|low|mid|full"}
- {"to": "sound", "cue": "C3", "change": "swap", "name": "<a sound of the same kind>"}
- {"to": "sound", "cue": "C3", "change": "remove"}
- {"to": "sound", "change": "add", "before": "L5", "type": "sfx|music", "action": "once|loop|sting", "name": "<name>", "level": "low"}
- {"to": "editor", "line": "L5", "pause_before": 900}
- {"to": "voice", "line": "L7", "emotion": "<emotion>", "pace": 0.9, "loudness": 1.0, "expressiveness": 0.6,
   "narration": "<one narration sentence in Bengali that tells this moment>"}
  (absolute values: pace 0.75-1.25, 1 is natural; loudness 0.5-1.8, 1 is normal; expressiveness 0.3 steady to 1.0 very lively)
  Every voice note also gives "narration": how the narrator would tell that moment, in the third person, in the
  story's spoken Bengali. It is used if the line has already been retaken and still falls short.
- {"to": "narrator", "line": "L9", "text": "<one narration sentence in Bengali>", "emotion": "<emotion>"}
  Use this when a character's VOICE cannot carry the feeling the moment needs (flat, wrong for the emotion,
  and a retake would not fix it): the narrator tells that moment instead, in the third person, in the
  story's spoken Bengali, keeping what is said and felt. Example: a flat "তুই সারারাত জেগে বসে রইলি?" becomes
  "ঘুম ভেঙে পোস্টমাস্টার রতনকে জিজ্ঞেস করলেন, সে কি সারারাত জেগে বসে ছিল?". The whole line of that character
  is replaced, every phrase of it. Use it only where it helps; most lines should stay with the characters.
Every note also has "why": a few words. {{FINAL}}
Music tracks: {{MUSIC}}. Stings: {{STINGS}}. Ambience loops: {{LOOPS}}. One-shot sounds: {{ONCE}}.
Emotions: {{EMOTIONS}}.
THE TIMELINE (seconds):
{{TIMELINE}}
Return ONLY JSON: {"verdict": "ready" or "fix", "summary": "one sentence", "notes": [...]}"""


def _index(scenes: list[dict], timeline: dict) -> tuple[list, list, str]:
    """Number every line (L1…) and sound cue (C1…) across the section, with their times."""
    starts = [(e["t"], e["dur"]) for e in timeline.get("events", []) if e.get("line")]
    lines, cues, rows, k, prev_end = [], [], [], 0, 0.0
    for si, sc in enumerate(scenes):
        for ei, e in enumerate(sc["events"]):
            if e["type"] == "line":
                t, dur = starts[k] if k < len(starts) else (prev_end, 0.0)
                lines.append((si, ei))
                rows.append(f"L{len(lines)} {t:6.1f}s  {e['speaker']} ({e.get('emotion', '')}): {e['text'][:80]}")
                prev_end, k = t + dur, k + 1
            elif e["type"] in ("music", "sfx"):
                cues.append((si, ei))
                what = " ".join(str(e[x]) for x in ("type", "action", "name", "level") if e.get(x))
                rows.append(f"C{len(cues)} ~{prev_end:5.1f}s  [{what}]")
    return lines, cues, "\n".join(rows)


def final_check(audio: Path, scenes: list[dict], timeline: dict, final: bool, reference: dict | None = None,
                measured: dict | None = None) -> dict:
    """reference: drama.reference.build's result, or None; measured: measured_pass's report, or None."""
    if not any(e.get("line") for e in timeline.get("events", [])):
        raise ValueError("the section has no speech; nothing to check")
    _, _, rows = _index(scenes, timeline)
    fill = {"MAX": MAX_NOTES, "TIMELINE": rows, "MUSIC": ", ".join(d.MUSIC_TRACKS), "STINGS": ", ".join(d.STINGS),
            "LOOPS": ", ".join(d.SFX_LOOPS), "ONCE": ", ".join(d.SFX_ONCE), "EMOTIONS": ", ".join(d.EMOTIONS),
            "FINAL": "This is the last round: note only what really matters." if final else ""}
    prompt = FINAL_PROMPT
    for k, v in fill.items():
        prompt = prompt.replace("{{" + k + "}}", str(v))
    clips = [("THE FINISHED SECTION (Bengali)", audio)]
    if reference:
        from . import reference as ref
        listen = reference.get(ref.LISTEN) or next(iter(reference.values()))
        table = MEASURED_RULES.replace("{{TABLE}}", measured_table(measured)) if measured else ""
        prompt += REFERENCE_RULES.replace("{{REFERENCE}}", ref.transcript(listen["rows"])).replace("{{MEASURED}}", table)
        clips = [("THE EXPRESSIVE REFERENCE (Hindi, the same lines)", listen["wav"])] + clips
    out = gemini.ask(prompt, clips, temperature=0.2)
    return {"verdict": out.get("verdict", "ready"), "summary": str(out.get("summary", ""))[:300],
            "notes": out.get("notes") if isinstance(out.get("notes"), list) else []}


def _ref(tag: str, prefix: str, items: list):
    try:
        i = int(str(tag).strip().upper().lstrip(prefix)) - 1
        return items[i] if 0 <= i < len(items) else None
    except ValueError:
        return None


def _line_group(scenes: list[dict], ref: tuple) -> list[tuple]:
    """Every phrase of the line that the phrase at ref belongs to."""
    si, ei = ref
    ev = scenes[si]["events"]
    a = ei
    while a > 0 and ev[a].get("phrase") and ev[a - 1]["type"] == "line":
        a -= 1
    b = a + 1
    while b < len(ev) and ev[b]["type"] == "line" and ev[b].get("phrase") and ev[b]["speaker"] == ev[a]["speaker"]:
        b += 1
    return [(si, k) for k in range(a, b)]


def apply_notes(scenes: list[dict], timeline: dict, notes: list, cast: dict, budget: float,
                retaken: set | None = None) -> tuple[list, list, float]:
    """Turn the notes into edits of the scenes. Returns (applied, skipped, cost of retakes and narration).
    retaken: the texts of lines already retaken in an earlier round. A voice note on one of them becomes a
    narrator note with the note's own "narration": the voice has had its chance."""
    lines, cues, _ = _index(scenes, timeline)
    retaken = retaken or set()
    converted = []
    for note in notes:
        if note.get("to") == "voice" and note.get("narration"):
            ref = _ref(note.get("line"), "L", lines)
            if ref:
                group = _line_group(scenes, ref)
                text = " ".join(scenes[s]["events"][k]["text"] for s, k in group)
                if any(scenes[s]["events"][k]["text"] in retaken for s, k in group) or text in retaken:
                    note = {"to": "narrator", "line": note["line"], "text": note["narration"],
                            "emotion": note.get("emotion"), "why": "retaken once and still short of the feeling: "
                            + str(note.get("why", ""))}
        converted.append(note)
    notes = converted
    applied, skipped, spent = [], [], 0.0
    removed, adds, narrations = set(), [], {}
    for note in notes[:MAX_NOTES]:
        to = note.get("to")
        ok = False
        if to == "sound" and note.get("change") == "add":
            ref = _ref(note.get("before"), "L", lines + [None])
            cue = sound.check([{"before": 1, **{k: note.get(k) for k in ("type", "action", "name", "level")}}], 1)
            if cue and (ref or str(note.get("before", "")).upper() == f"L{len(lines) + 1}"):
                adds.append((ref, cue[0][1]))
                ok = True
        elif to == "sound":
            ref = _ref(note.get("cue"), "C", cues)
            if ref and ref not in removed:
                e = scenes[ref[0]]["events"][ref[1]]
                ch = note.get("change")
                if ch == "level" and note.get("level") in d.LEVELS and "level" in e:
                    e["level"] = note["level"]
                    ok = True
                elif ch == "remove":
                    removed.add(ref)
                    ok = True
                elif ch == "swap":
                    kind = (d.MUSIC_TRACKS if e["type"] == "music" and e.get("action") in ("start", "crossfade") else
                            d.STINGS if e.get("action") == "sting" else
                            d.SFX_LOOPS if e.get("action") == "loop" else d.SFX_ONCE if e.get("action") == "once" else [])
                    if note.get("name") in kind:
                        e["name"] = note["name"]
                        ok = True
        elif to == "editor":
            ref = _ref(note.get("line"), "L", lines)
            if ref:
                try:
                    scenes[ref[0]]["events"][ref[1]]["pause_before"] = int(min(3000, max(0, int(note.get("pause_before")))))
                    ok = True
                except (TypeError, ValueError):
                    pass
        elif to == "narrator":
            ref = _ref(note.get("line"), "L", lines)
            text = str(note.get("text", "")).strip()
            bengali = sum(0x0980 <= ord(ch) <= 0x09FF for ch in text)
            if ref and text and len(text) <= MAX_NARRATION and bengali >= 0.5 * len(text.replace(" ", "")):
                group = _line_group(scenes, ref)
                first = scenes[group[0][0]]["events"][group[0][1]]
                if first["speaker"] != "narrator" and not any(g in removed for g in group):
                    emo = note.get("emotion") if note.get("emotion") in d.EMOTIONS else "tender"
                    new = {"type": "line", "speaker": "narrator", "emotion": emo, "text": text,
                           "perf": {"pace": 0.92, "loudness": 0.9, "temperature": 0.66},
                           "pause_before": first.get("pause_before", 400), "note": "told by the narrator",
                           "replaces": {"speaker": first["speaker"],
                                        "text": " ".join(scenes[s]["events"][k]["text"] for s, k in group)},
                           "narrated": str(note.get("why", ""))[:200]}
                    v = cast.get("narrator")
                    cost = uncached_chars(text, v, emo, new["perf"]) * TTS_COST[v["model"]] if v else 0.0
                    if v and spent + cost <= budget:
                        removed.update(group)
                        narrations[group[0]] = new
                        spent += cost
                        ok = True
        elif to == "voice":
            ref = _ref(note.get("line"), "L", lines)
            if ref:
                e = scenes[ref[0]]["events"][ref[1]]
                new = dict(e, perf=dict(e.get("perf") or {"pace": 0.95, "loudness": 1.0, "temperature": 0.7}))
                if note.get("emotion") in d.EMOTIONS:
                    new["emotion"] = note["emotion"]
                for k, lo, hi in (("pace", 0.75, 1.25), ("loudness", 0.5, 1.8)):
                    if isinstance(note.get(k), (int, float)):
                        new["perf"][k] = round(min(hi, max(lo, float(note[k]))), 2)
                if isinstance(note.get("expressiveness"), (int, float)):  # absolute, like pace and loudness
                    new["perf"]["temperature"] = round(min(1.0, max(0.3, float(note["expressiveness"]))), 2)
                v = cast.get(e["speaker"], cast["narrator"])
                cost = uncached_chars(new["text"], v, new["emotion"], new["perf"]) * TTS_COST[v["model"]]
                if spent + cost <= budget:
                    new["retake"] = str(note.get("why", ""))[:200]
                    retaken.add(new["text"])
                    e.clear()
                    e.update(new)
                    spent += cost
                    ok = True
        (applied if ok else skipped).append(note)
    skipped += notes[MAX_NOTES:]
    for si, sc in enumerate(scenes):  # removals and additions last, so the numbering above stays valid
        line_refs = [r for r in adds if r[0] and r[0][0] == si]
        events = []
        for ei, e in enumerate(sc["events"]):
            events += [c for r, c in line_refs if r[1] == ei]
            if (si, ei) in narrations:
                events.append(narrations[(si, ei)])
            if (si, ei) not in removed:
                events.append(e)
        if si == len(scenes) - 1:
            events += [c for r, c in adds if r is None]
        sc["events"] = events
    return applied, skipped, round(spent, 2)


# ---------- the measured pass: expressiveness by the numbers ----------
def _line_clips(scenes: list[dict], ln: dict, cast: dict) -> list:
    from .voice import render_line
    clips = []
    for si, ei in ln["events"]:
        e = scenes[si]["events"][ei]
        clips += render_line(e["text"], cast.get(e["speaker"], cast["narrator"]), e["emotion"], e.get("perf"))
    return clips


def measured_pass(scenes: list[dict], cast: dict, refs: dict, budget: float, say=None) -> tuple[dict, float]:
    """Measure every line against the references and re-voice the ones whose shape is flat or overdone,
    at most MEASURED_TRIES times each, within budget. Edits the scenes in place.
    Returns (report, ₹ spent). The report lists every line's gap before and after, the lines still short,
    and each voice's overall liveliness compared with the references."""
    from . import prosody as Z
    from . import reference as R
    from .voice import TTS_COST, uncached_chars
    lns = R.lines(scenes)
    beng = [{"line": k, "speaker": ln["speaker"], "f": Z.features(_line_clips(scenes, ln, cast), ln["text"])}
            for k, ln in enumerate(lns)]
    refrows = {lang: [{"line": r["line"], "f": Z.features([Path(p) for p in r["clips"]], r["text"])} for r in v["rows"]]
               for lang, v in refs.items()}
    rows = Z.compare(beng, refrows)
    stats = Z.speaker_stats(beng)
    spent, fixed, short = 0.0, [], []
    for row in rows:
        if row["verdict"] == "fits":
            continue
        ln = lns[row["line"]]
        evs = [scenes[si]["events"][ei] for si, ei in ln["events"]]
        before = row["energy_gap"]
        best = (abs(before), [dict(e.get("perf") or {"pace": 0.95, "loudness": 1.0, "temperature": 0.7}) for e in evs], row)
        cur = row
        for attempt in range(MEASURED_TRIES):
            base = dict(evs[0].get("perf") or {"pace": 0.95, "loudness": 1.0, "temperature": 0.7})
            want = Z.settings_for(cur, base, stats[ln["speaker"]])
            fac_p = want["pace"] / max(0.5, base.get("pace", 1.0))
            fac_l = want["loudness"] / max(0.3, base.get("loudness", 1.0))
            d_t = want["temperature"] - base.get("temperature", 0.7)
            new = []
            for e in evs:
                p = dict(e.get("perf") or {"pace": 0.95, "loudness": 1.0, "temperature": 0.7})
                new.append({"pace": round(min(1.25, max(0.75, p.get("pace", 1.0) * fac_p)), 2),
                            "loudness": round(min(1.8, max(0.5, p.get("loudness", 1.0) * fac_l)), 2),
                            "temperature": round(min(1.0, max(0.3, p.get("temperature", 0.7) + d_t)), 2)})
            v = cast.get(ln["speaker"], cast["narrator"])
            cost = sum(uncached_chars(e["text"], v, e["emotion"], p) for e, p in zip(evs, new)) * TTS_COST[v["model"]]
            if spent + cost > budget:
                break
            for e, p in zip(evs, new):
                e["perf"] = p
            spent += cost
            f = Z.features(_line_clips(scenes, ln, cast), ln["text"])
            z = Z.line_z(f, stats[ln["speaker"]])
            gap = {k: row["target"][k] - z[k] for k in Z.FEATURES}
            energy = (gap["range"] + gap["loud"] + gap["dyn"]) / 3
            cur = dict(row, f=f, gap=gap, energy_gap=round(energy, 2))
            if say:
                say(f"  measured: L{ln['refs'][0]} {ln['speaker']} gap {before:+.2f} → {energy:+.2f}")
            if abs(energy) < best[0]:
                best = (abs(energy), [dict(p) for p in new], cur)
            if -Z.OVER <= energy <= Z.FLAT:
                break
        for e, p in zip(evs, best[1]):   # keep the closest take
            e["perf"] = p
            e["measured"] = round(best[2]["energy_gap"], 2)
        after = best[2]["energy_gap"]
        (fixed if -Z.OVER <= after <= Z.FLAT else short).append(
            {"lines": ln["refs"], "speaker": ln["speaker"], "before": before, "after": after, "text": ln["text"][:60]})
    report = {"lines": [{"lines": lns[r["line"]]["refs"], "speaker": r["speaker"], "gap": r["energy_gap"], "verdict": r["verdict"]}
                        for r in rows],
              "fixed": fixed, "short": short, "voices": Z.speaker_ratios(beng, refrows)}
    return report, round(spent, 2)


def measured_table(m: dict) -> str:
    def span(ls):
        return f"L{ls[0]}" if ls[0] == ls[-1] else f"L{ls[0]}-L{ls[-1]}"
    out = ["Per line (energy gap: + means the references are livelier than the Bengali, in deviations):"]
    out += [f"{span(r['lines'])} {r['speaker']}: {r['gap']:+.2f} ({r['verdict']})" for r in m["lines"]]
    if m["fixed"]:
        out.append("Re-voiced and now close: " + "; ".join(f"{span(x['lines'])} {x['before']:+.2f}→{x['after']:+.2f}" for x in m["fixed"]))
    if m["short"]:
        out.append("Still short after re-voicing: " + "; ".join(f"{span(x['lines'])} {x['speaker']} {x['after']:+.2f}" for x in m["short"]))
    out.append("Each voice overall (pitch range and loudness variation, Bengali ÷ references; below 0.8 is flatter "
               "than the part): " + "; ".join(f"{s}: range {v.get('range')}, dynamics {v.get('dyn')}" for s, v in m["voices"].items()))
    return "\n".join(out)
