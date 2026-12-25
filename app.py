"""Shruti Natok web app: upload a Bengali story, get a directed audio drama.

    .venv/bin/python app.py      # then open http://127.0.0.1:7860
"""
import json
import shutil
import uuid
from pathlib import Path

import gradio as gr

from drama import credits, director
from drama import directions as D
from drama.bible import make_bible
from drama.chapters import split_chapters
from drama.ingest import IngestError, from_file, from_text, reading_cost
from drama.mix import render
from drama.script import clean_events, parse, spoken_chars, to_text, write_scene
from drama.voice import BN_V4, TTS_COST, V3, series_cast, uncached_chars

ROOT = Path(__file__).resolve().parent
SESSIONS = ROOT / "out" / "sessions"
EXAMPLE = ROOT / "examples" / "postmaster"
VOICES = [("bulbul:v4-flash", s) for s in BN_V4] + [("bulbul:v3", s) for s in V3]
VOICE_MODEL = {s: m for m, s in VOICES}
EMO_BN = {"neutral": "", "hushed": "নিচু স্বরে", "whisper": "ফিসফিস করে", "scared": "ভয়ে",
          "angry": "রেগে", "shout": "চিৎকার করে", "tender": "স্নেহে", "sad": "দুঃখে",
          "laughing": "হেসে", "sly": "চতুরভাবে", "distant": "দূর থেকে", "excited": "উৎসাহে",
          "weary": "ক্লান্ত স্বরে"}


# ---------- session files ----------
def sdir(sess: str) -> Path:
    return SESSIONS / sess


def load(sess: str, name: str):
    return json.loads((sdir(sess) / f"{name}.json").read_text())


def save(sess: str, name: str, data) -> None:
    (sdir(sess) / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))


# ---------- views ----------
def names(bible: dict) -> dict:
    out = {"narrator": "কথক"}
    out.update({c["id"]: c["name"] for c in bible["characters"]})
    return out


def describe(e: dict) -> str:
    """A direction in plain English for the read-only script view."""
    a, n, lvl, ms = e.get("action", ""), e.get("name", "").replace("_", " "), e.get("level", ""), e.get("ms", 0)
    secs = f", {ms / 1000:g}s" if ms else ""
    if e["type"] == "pause":
        return f"pause {e.get('ms', 1000) / 1000:g}s"
    if e["type"] == "music":
        return {"start": f"music: {n} begins ({lvl or 'bed'}{secs})", "crossfade": f"music: crossfade to {n}{secs}",
                "swell": f"music swells{secs}", "sting": f"sting: {n}", "fade_out": f"music fades out{secs}",
                "stop": "music cuts to silence", "duck": "music drops", "unduck": "music returns"}.get(a, f"music {a}")
    return {"loop": f"sound: {n} (keeps running)", "once": f"sound: {n}", "stop": f"sound: {n} fades{secs}"}.get(a, n)


def script_md(bible: dict, scenes: list) -> str:
    who = names(bible)
    out = []
    for sc in scenes:
        title = next((s["title"] for s in bible["scenes"] if s["n"] == sc["scene"]), "")
        out.append(f"### দৃশ্য {sc['scene']}: {title}")
        if sc.get("arc"):
            out.append("<span style='opacity:.7'>Arc: " + " → ".join(b.get("mood", "") for b in sc["arc"]) + "</span>")
        for e in sc["events"]:
            if e["type"] == "line":
                emo = EMO_BN.get(e["emotion"], "")
                note = f" — {e['note']}" if e.get("note") else ""
                out.append(f"**{who.get(e['speaker'], e['speaker'])}**" + (f" *({emo}{note})*" if emo or note else "")
                           + f": {e['text']}")
            else:
                out.append(f"<span style='opacity:.6;font-size:.9em'>— {describe(e)}</span>")
        out.append("")
    return "\n\n".join(out)


def director_md(sess: str) -> str:
    f = sdir(sess) / "director.json"
    if not f.exists():
        return ""
    d = json.loads(f.read_text())
    who = names(load(sess, "bible"))
    out = ["\n\n**Director's notes**", f"*{d.get('note', '')}*"]
    out += [f"- **{who.get(r, r)}**: {why}" for r, why in d.get("reasons", {}).items() if why]
    for e in d.get("scene_reviews", []):
        verdict = "approved" if e["first_verdict"] == "approve" else "sent back for a rewrite"
        out.append(f"- Scene {e['scene']}: {verdict}" + (f": {e['notes']}" if e.get("notes") and e["first_verdict"] != "approve" else ""))
    return "\n".join(out)


def chapters_md(sess: str) -> str:
    f = sdir(sess) / "chapters.json"
    if not f.exists():
        return ""
    chs = json.loads(f.read_text())
    cur = next((c["current"] for c in chs if "current" in c), 1)
    chs = [c for c in chs if "n" in c]
    if len(chs) < 2:
        return ""
    rows = "\n".join(f"- {'**' if c['n'] == cur else ''}{c['n']}. {c['title'] or 'অংশ'} ({c['chars']:,} characters)"
                     f"{'** ← this drama' if c['n'] == cur else ''}" for c in chs)
    return f"\n\n**Chapters found ({len(chs)})**: each becomes its own episode.\n{rows}"


def overview_md(bible: dict, scenes: list) -> str:
    chars = "\n".join(f"- **{c['name']}**: {c['personality']}" for c in bible["characters"])
    outline = "\n".join(f"{s['n']}. **{s['title']}**: {s['purpose']}" for s in bible["scenes"])
    words = sum(spoken_chars(s["events"]) for s in scenes)
    return (f"## {bible['title']}\n*{bible.get('author', '')}* · {bible['genre'].replace('_', ' ')} · "
            f"about {bible.get('minutes', 10)} minutes · {words:,} spoken characters\n\n"
            f"{bible['synopsis']}\n\n**Characters**\n{chars}\n\n**Scenes**\n{outline}")


def cast_rows(bible: dict, voices: dict, sess: str = "") -> list:
    who = names(bible)
    f = sdir(sess) / "director.json" if sess else None
    why = json.loads(f.read_text()).get("reasons", {}) if f and f.exists() else {}
    return [[k, who.get(k, k), v["speaker"], v["pace"], v["pitch"], why.get(k, "")] for k, v in voices.items()]


def cost_md(sess: str) -> str:
    bible, scenes, voices = load(sess, "bible"), load(sess, "scenes"), load(sess, "cast")
    cost = 0.0
    for sc in scenes:
        for e in sc["events"]:
            if e["type"] == "line":
                v = voices.get(e["speaker"], voices["narrator"])
                cost += uncached_chars(e["text"], v, e["emotion"]) * TTS_COST[v["model"]]
    return f"New speech to generate: **about ₹{cost:.2f}** (unchanged lines are free)"


def badge() -> str:
    s = credits.summary()
    return (f"Hackathon credits: **₹{s['remaining']:.0f} left** of ₹{s['budget']:.0f} · "
            f"today ₹{s['spent_today']:.0f} of ₹{s['today_allowance']:.0f}")


def all_views(sess: str):
    bible, scenes, voices = load(sess, "bible"), load(sess, "scenes"), load(sess, "cast")
    story_file = sdir(sess) / "story.txt"
    choices = [f"{s['n']}. {s['title']}" for s in bible["scenes"]]
    return (sess, overview_md(bible, scenes) + chapters_md(sess) + director_md(sess), script_md(bible, scenes),
            gr.update(choices=choices, value=choices[0]), to_text(scenes[0]["events"]),
            cast_rows(bible, voices, sess), json.dumps(bible, ensure_ascii=False, indent=1),
            story_file.read_text() if story_file.exists() else "", cost_md(sess),
            gr.update(visible=True), badge())


# ---------- actions ----------
def direct_and_cast(sess: str, bible: dict, progress) -> None:
    """Writer drafts, director reviews (one rewrite at most), then the director casts."""
    story_file = sdir(sess) / "story.txt"
    scenes, log = director.write_directed(
        bible, story=story_file.read_text() if story_file.exists() else "", on_progress=lambda n, total, what: progress(0.25 + 0.65 * (n - 1) / total,
                                                           desc=f"Scene {n} of {total}: {what}…"))
    save(sess, "scenes", scenes)
    progress(0.92, desc="The director is casting the voices…")
    voices, notes = director.cast(bible)
    save(sess, "cast", voices)
    save(sess, "director", {**notes, "scene_reviews": log})


def write_drama(upload, pasted, minutes, rights, chapter, progress=gr.Progress()):
    if not rights:
        raise gr.Error("Please confirm the story is public domain or yours to use.")
    try:
        progress(0.02, desc="Reading the story…")
        story = from_file(upload) if upload else from_text(pasted or "")
    except IngestError as e:
        raise gr.Error(str(e))
    chapters = split_chapters(story)
    k = min(max(1, int(chapter or 1)), len(chapters))
    ch = chapters[k - 1]
    sess = uuid.uuid4().hex[:12]
    sdir(sess).mkdir(parents=True)
    (sdir(sess) / "full_story.txt").write_text(story)
    (sdir(sess) / "story.txt").write_text(ch["text"])
    save(sess, "chapters", [{"n": c["n"], "title": c["title"], "chars": len(c["text"])} for c in chapters] + [{"current": k}])
    progress(0.1, desc=f"Understanding chapter {k} of {len(chapters)}…" if len(chapters) > 1 else "Understanding the whole story…")
    bible = make_bible(ch["text"], int(minutes))
    save(sess, "bible", bible)
    direct_and_cast(sess, bible, progress)
    return all_views(sess)


def reading_note(upload):
    if not upload:
        return ""
    try:
        cost = reading_cost(upload)
    except Exception:
        return ""
    return "Reading this file is free." if cost == 0 else f"Reading this file with Sarvam Vision costs about ₹{cost:.2f}."


def load_example():
    sess = "example-" + uuid.uuid4().hex[:6]
    shutil.copytree(EXAMPLE, sdir(sess))
    return all_views(sess)


def scene_index(choice: str) -> int:
    return int(choice.split(".")[0]) - 1


def pick_scene(sess, choice):
    return to_text(load(sess, "scenes")[scene_index(choice)]["events"])


def save_scene(sess, choice, text):
    bible, scenes = load(sess, "bible"), load(sess, "scenes")
    i = scene_index(choice)
    events = clean_events(parse(text), bible)
    if not any(e["type"] == "line" for e in events):
        raise gr.Error("No lines found. Lines look like: RATAN (sad): …")
    scenes[i] = {"scene": scenes[i]["scene"], "events": events, "spoken_chars": spoken_chars(events)}
    save(sess, "scenes", scenes)
    return script_md(bible, scenes), to_text(events), cost_md(sess), "Scene saved."


def rewrite(sess, choice, notes, progress=gr.Progress()):
    bible, scenes = load(sess, "bible"), load(sess, "scenes")
    i = scene_index(choice)
    prev = "\n".join(e["text"] for e in scenes[i - 1]["events"] if e["type"] == "line")[-400:] if i else ""
    progress(0.2, desc="Rewriting the scene…")
    story_file = sdir(sess) / "story.txt"
    scenes[i] = write_scene(bible, bible["scenes"][i]["n"], prev, notes or "",
                            story=story_file.read_text() if story_file.exists() else "")
    save(sess, "scenes", scenes)
    return script_md(bible, scenes), to_text(scenes[i]["events"]), cost_md(sess), "Scene rewritten.", badge()


def save_cast(sess, table):
    rows = table.values.tolist() if hasattr(table, "values") else table
    bible, voices = load(sess, "bible"), load(sess, "cast")
    for role, _, speaker, pace, pitch, *_ in rows:
        speaker = str(speaker).strip()
        if speaker not in VOICE_MODEL:
            raise gr.Error(f"Unknown voice '{speaker}'. Pick one from the list below the table.")
        voices[role] = {"model": VOICE_MODEL[speaker], "speaker": speaker,
                        "pace": min(1.5, max(0.6, float(pace))), "pitch": min(0.4, max(-0.4, float(pitch)))}
    save(sess, "cast", voices)
    return cast_rows(bible, voices, sess), cost_md(sess), "Cast saved."


def save_bible(sess, text):
    try:
        bible = json.loads(text)
    except json.JSONDecodeError as e:
        raise gr.Error(f"The story bible isn't valid JSON: {e}")
    save(sess, "bible", bible)
    return "Story bible saved. Rewrite scenes to apply it."


def rebuild_all(sess, story_text, minutes, progress=gr.Progress()):
    """Re-read the (edited) story, rebuild the bible and every scene."""
    story = from_text(story_text)
    (sdir(sess) / "story.txt").write_text(story)
    progress(0.1, desc="Understanding the story…")
    bible = make_bible(story, int(minutes))
    save(sess, "bible", bible)
    direct_and_cast(sess, bible, progress)
    return all_views(sess)


def rewrite_all_from_bible(sess, progress=gr.Progress()):
    bible = load(sess, "bible")
    direct_and_cast(sess, bible, progress)
    return all_views(sess)


def do_render(sess, progress=gr.Progress()):
    bible, scenes, voices = load(sess, "bible"), load(sess, "scenes"), load(sess, "cast")
    s = credits.summary()
    out = sdir(sess) / "drama.mp3"
    if sess.startswith("example-") and not out.exists():
        # the demo never voices anything: it only plays a finished drama when one is included
        raise gr.Error("The full Postmaster drama is being remade with the current pipeline. "
                       "Listen to the example excerpt and video in examples/postmaster/ meanwhile.")
    if sess.startswith("example-") and out.exists() and not any(
            uncached_chars(e["text"], voices.get(e["speaker"], voices["narrator"]), e["emotion"])
            for sc in scenes for e in sc["events"] if e["type"] == "line"):
        pass  # untouched demo: the finished MP3 is already there
    else:
        if s["remaining"] <= 0:
            raise gr.Error("No hackathon credits left.")
        render(bible, scenes, voices, out, on_progress=lambda i, n: progress(i / n, desc=f"Voicing line {i} of {n}…"))
    chapters = json.loads(out.with_suffix(".timeline.json").read_text())["chapters"] \
        if out.with_suffix(".timeline.json").exists() else []
    ch = "\n".join(f"- {int(t // 60)}:{int(t % 60):02d} {name}" for t, name in chapters)
    return str(out), ch, cost_md(sess), badge()


# ---------- layout ----------
VOICE_HELP = ("**Voices.** Bengali personas (Bulbul v4): " + ", ".join(BN_V4) +
              ". Bulbul v3: " + ", ".join(V3) + ". Pace 0.6–1.5, pitch −0.4 to 0.4.")
CUE_HELP = (
    "**Format.** One item per line. `SPEAKER (emotion): text`, or a cue in brackets:\n"
    "`[MUSIC start <track> <level> <ms>]` `[MUSIC crossfade <track> <level> <ms>]` `[MUSIC swell <level> <ms>]` "
    "`[MUSIC sting <sting>]` `[MUSIC fade_out <ms>]` `[MUSIC stop]` · `[SFX loop <ambience> <level>]` "
    "`[SFX once <sound> <level>]` `[SFX stop <ambience> <ms>]` · `[PAUSE <ms>]`\n\n"
    "**Acting marks** inside the brackets, separated by `·`: emotion first, then pace "
    "(slow, measured, normal, brisk, fast), volume (whisper, soft, normal, raised, loud), "
    "expressiveness (restrained, natural, expressive, heightened), `pause 600` and a \"note\". "
    "Example: `RATAN (sad · slow · soft · pause 600 · \"voice catching\"): …`\n\n"
    f"**Music:** {', '.join(D.MUSIC_TRACKS)} · **Stings:** {', '.join(D.STINGS)} · "
    f"**Ambience:** {', '.join(D.SFX_LOOPS)} · **Sounds:** {', '.join(D.SFX_ONCE)} · "
    f"**Emotions:** {', '.join(D.EMOTIONS)} · **Levels:** bed, low, mid, full")

CSS = """
.gradio-container{max-width:1100px!important}
#title h1{font-size:2.4rem;margin:0}
#script{max-height:640px;overflow-y:auto;padding:4px 12px;border:1px solid var(--border-color-primary);border-radius:8px}
"""

with gr.Blocks(title="Shruti Natok") as app:
    sess = gr.State("")
    gr.Markdown("# শ্রুতি নাটক · Shruti Natok\nTurn a Bengali story into a full-cast audio drama: "
                "narrator, a voice for every character, music and sound effects.", elem_id="title")
    credit = gr.Markdown(badge())

    with gr.Row():
        with gr.Column(scale=3):
            upload = gr.File(label="Upload a story (.txt, .docx, .pdf, .jpg, .png · up to 100 pages)",
                             file_types=[".txt", ".docx", ".pdf", ".jpg", ".jpeg", ".png"], type="filepath")
            pasted = gr.Textbox(label="…or paste the story in Bengali", lines=6, max_lines=12)
        with gr.Column(scale=2):
            minutes = gr.Radio(["5", "10", "15"], value="10", label="Drama length per chapter (minutes)")
            chapter = gr.Number(value=1, precision=0, minimum=1, label="Chapter to dramatize (long stories are split into chapters)")
            read_cost = gr.Markdown()
            rights = gr.Checkbox(label="This story is public domain or I have the rights to it")
            go = gr.Button("Write the drama", variant="primary")
            demo = gr.Button("Try the demo: Tagore's Postmaster (no credits)")

    with gr.Column(visible=False) as result:
        with gr.Row():
            with gr.Column(scale=2):
                overview = gr.Markdown()
            with gr.Column(scale=3):
                gr.Markdown("### Script and directions")
                script_view = gr.Markdown(elem_id="script")

        edit_btn = gr.Button("Edit script & directions", variant="secondary")
        with gr.Column(visible=False) as editor:
            with gr.Tab("Scene script"):
                scene_pick = gr.Dropdown(label="Scene", choices=[])
                scene_text = gr.Code(label="Lines and cues (edit freely)", language=None, lines=22)
                with gr.Row():
                    save_btn = gr.Button("Save scene", variant="primary")
                    notes = gr.Textbox(label="Notes for a rewrite", placeholder="e.g. make Ratan more playful; "
                                       "less narration; add thunder before the fever", scale=3)
                    rewrite_btn = gr.Button("Rewrite this scene")
                status = gr.Markdown()
                gr.Markdown(CUE_HELP)
            with gr.Tab("Cast"):
                cast_table = gr.Dataframe(headers=["role", "name", "voice", "pace", "pitch", "director's reason"],
                                          datatype=["str", "str", "str", "number", "number", "str"],
                                          interactive=True, column_count=(6, "fixed"), wrap=True)
                cast_btn = gr.Button("Save cast", variant="primary")
                cast_status = gr.Markdown()
                gr.Markdown(VOICE_HELP)
            with gr.Tab("Story bible"):
                bible_text = gr.Code(label="Characters, tone and scene outline (JSON)", language="json", lines=22)
                with gr.Row():
                    bible_btn = gr.Button("Save story bible")
                    bible_all = gr.Button("Rewrite all scenes from this bible")
                bible_status = gr.Markdown()
            with gr.Tab("Original story"):
                story_text = gr.Textbox(label="Story text (edit, then rebuild everything)", lines=16)
                rebuild = gr.Button("Rebuild the drama from this text")

        cost = gr.Markdown()
        render_btn = gr.Button("Render the audio drama", variant="primary")
        audio = gr.Audio(label="Your audio drama", type="filepath")
        chapters = gr.Markdown()

    views = [sess, overview, script_view, scene_pick, scene_text, cast_table, bible_text, story_text,
             cost, result, credit]
    go.click(write_drama, [upload, pasted, minutes, rights, chapter], views)
    upload.change(reading_note, upload, read_cost)
    demo.click(load_example, None, views)
    edit_open = gr.State(False)
    edit_btn.click(lambda o: (not o, gr.update(visible=not o),
                              gr.update(value="Hide editor" if not o else "Edit script & directions")),
                   edit_open, [edit_open, editor, edit_btn])
    scene_pick.change(pick_scene, [sess, scene_pick], scene_text)
    save_btn.click(save_scene, [sess, scene_pick, scene_text], [script_view, scene_text, cost, status])
    rewrite_btn.click(rewrite, [sess, scene_pick, notes], [script_view, scene_text, cost, status, credit])
    cast_btn.click(save_cast, [sess, cast_table], [cast_table, cost, cast_status])
    bible_btn.click(save_bible, [sess, bible_text], bible_status)
    bible_all.click(rewrite_all_from_bible, sess, views)
    rebuild.click(rebuild_all, [sess, story_text, minutes], views)
    render_btn.click(do_render, sess, [audio, chapters, cost, credit])

if __name__ == "__main__":
    app.launch(server_name="127.0.0.1", css=CSS, theme=gr.themes.Soft(primary_hue="red"))
