"""Shruti Natok web app: plan a drama from any Bengali story, then generate the sections you choose.

    .venv/bin/python app.py      # then open http://127.0.0.1:7860

1. Upload a story and choose the total length. "Plan the drama" reads and understands it and lays
   it out as episodes and scenes, with the time and cost of each.
2. Hold auditions: candidate voices read a line in character; Gemini listens and casts every role.
3. Choose a section (one scene or a whole episode), write it, then render it (voices, edited and mixed
   in Remotion). Every paid step shows its cost on the page first.
"""
import json
import shutil
import uuid
from pathlib import Path

import gradio as gr

from drama import credits
from drama import plan as P
from drama.ingest import IngestError, from_file, from_text, reading_cost

ROOT = Path(__file__).resolve().parent
SESSIONS = ROOT / "out" / "sessions"
EXAMPLE = ROOT / "examples" / "postmaster" / "plan"
LENGTHS = ["5", "10", "15", "30", "60"]


def folder(sess: str) -> Path:
    return SESSIONS / sess


def badge() -> str:
    s = credits.summary()
    return (f"Credits: **₹{s['remaining']:.0f} left** of ₹{s['budget']:.0f} · "
            f"today ₹{s['spent_today']:.0f} of ₹{s['today_allowance']:.0f}")


# ---------- the layout ----------
def layout_md(sess: str) -> str:
    rows = P.sections(folder(sess))
    plan = json.loads((folder(sess) / "plan.json").read_text())
    out = [f"### The drama: {len(plan['episodes'])} episode(s), {len(rows)} scenes, about {plan['total_minutes']} minutes"]
    for e in plan["episodes"]:
        out.append(f"\n**Episode {e['n']}{': ' + e['title'] if e['title'] else ''}** · about {e['minutes']} min")
        for r in [r for r in rows if r["episode"] == e["n"]]:
            state = "✓ written" if r["written"] else f"write ₹{r['write_cost']:.2f}"
            out.append(f"- Scene {r['scene']}: **{r['title']}** · {r['minutes']} min · {state} · voice ≈ ₹{r['voice_cost']:.2f}  \n"
                       f"  <span style='opacity:.7'>{r['purpose']}</span>")
    return "\n".join(out)


def section_choices(sess: str) -> list[str]:
    rows = P.sections(folder(sess))
    choices = []
    for e in sorted({r["episode"] for r in rows}):
        choices.append(f"Episode {e} · all scenes")
        choices += [f"Episode {e} · Scene {r['scene']}: {r['title']}" for r in rows if r["episode"] == e]
    return choices


def parse_choice(sess: str, choice: str) -> tuple[int, list[int]]:
    ep = int(choice.split("·")[0].replace("Episode", "").strip())
    if "all scenes" in choice:
        return ep, [r["scene"] for r in P.sections(folder(sess)) if r["episode"] == ep]
    return ep, [int(choice.split("Scene")[1].split(":")[0].strip())]


def section_cost_md(sess: str, choice: str) -> str:
    if not sess or not choice:
        return ""
    ep, ns = parse_choice(sess, choice)
    rows = [r for r in P.sections(folder(sess)) if r["episode"] == ep and r["scene"] in ns]
    w = sum(r["write_cost"] for r in rows)
    v = sum(r["voice_cost"] for r in rows)
    unwritten = sum(not r["written"] for r in rows)
    return (f"**This section:** {len(rows)} scene(s), about {sum(r['minutes'] for r in rows):.0f} min · "
            f"writing ₹{w:.2f}" + (f" ({unwritten} to write)" if unwritten else " (already written)") +
            f" · voicing ≈ ₹{v:.2f}")


# ---------- actions ----------
def reading_note(upload, pasted):
    try:
        if upload:
            cost = reading_cost(upload)
            note = "Reading this file is free." if cost == 0 else f"Reading this file costs about ₹{cost:.2f} (Sarvam Vision)."
            return note + " Planning costs a little more once the text is read."
        if pasted and pasted.strip():
            return f"Planning this story costs about ₹{P.planning_cost(pasted):.2f}."
    except Exception:
        pass
    return ""


def status_md(sess: str, ep: int, ns: list[int]) -> str:
    rows = {(r["episode"], r["scene"]): r for r in P.sections(folder(sess))}
    done = [sc for sc in P.scripts(folder(sess), ep, ns)]
    if not done:
        return "_Not written yet. Press **Write this section**._"
    parts = []
    for sc in done:
        rv = sc.get("review") or {}
        score = f" (checked against the original: {rv['fidelity']}/10)" if rv.get("fidelity") else ""
        parts.append(f"Scene {sc['scene']}: {rows[(ep, sc['scene'])]['title']}{score}")
    missing = len(ns) - len(done)
    return "**Written:** " + " · ".join(parts) + (f" · {missing} scene(s) still to write" if missing else "")


def cast_md(sess: str) -> str:
    rep = P.cast_report(folder(sess))
    if not rep:
        return (f"**Cast: not chosen yet.** Auditions: candidate voices read a line in character, and Gemini listens "
                f"and casts every role. About ₹{P.audition_estimate(folder(sess)):.2f}, once per story.")
    bible = json.loads((folder(sess) / "ep01" / "bible.json").read_text())
    who = {"narrator": "কথক"} | {c["id"]: c["name"] for c in bible["characters"]}
    rows = []
    for role, take in rep["chosen"].items():
        voice = take.split(":", 1)[1].replace("_bn_conversational", "").replace("_bn_conversation", "").replace("_bn_suspense", "")
        sc = rep["scores"].get(take, {})
        rows.append(f"- **{who.get(role, role)}** → {voice} · fit {sc.get('fit', '?')}/10 · {rep['notes'].get(role, '')}")
    return "**Cast, chosen by auditions** (" + rep.get("by", "Gemini") + ")\n" + "\n".join(rows)


def hold_auditions(sess, progress=gr.Progress()):
    if sess.startswith("example-"):
        raise gr.Error("The example's cast is fixed; upload your own story to hold auditions.")
    if credits.summary()["remaining"] <= 0:
        raise gr.Error("No credits left.")
    progress(0.1, desc="Writing audition lines, recording every candidate, Gemini listening…")
    P.hold_auditions(folder(sess))
    return cast_md(sess), layout_md(sess), badge()


def views(sess: str):
    choices = section_choices(sess)
    first = choices[1] if len(choices) > 1 else choices[0]
    ep, ns = parse_choice(sess, first)
    return (sess, layout_md(sess), gr.update(choices=choices, value=first), section_cost_md(sess, first),
            status_md(sess, ep, ns), gr.update(visible=True), badge(), None, cast_md(sess))


def plan_drama(upload, pasted, minutes, rights, progress=gr.Progress()):
    if not rights:
        raise gr.Error("Please confirm the story is public domain or yours to use.")
    try:
        progress(0.02, desc="Reading the story…")
        story = from_file(upload) if upload else from_text(pasted or "")
    except IngestError as e:
        raise gr.Error(str(e))
    sess = uuid.uuid4().hex[:12]
    P.plan_story(story, int(minutes), folder(sess),
                 on_progress=lambda k, n: progress(0.1 + 0.85 * (k - 1) / n, desc=f"Understanding episode {k} of {n}…"))
    return views(sess)


def load_example():
    sess = "example-" + uuid.uuid4().hex[:6]
    shutil.copytree(EXAMPLE, folder(sess))
    return views(sess)


def pick_section(sess, choice):
    ep, ns = parse_choice(sess, choice)
    return section_cost_md(sess, choice), status_md(sess, ep, ns)


def write_section(sess, choice, progress=gr.Progress()):
    if sess.startswith("example-"):
        raise gr.Error("The example shows a finished plan and scripts; upload your own story to write new scenes.")
    ep, ns = parse_choice(sess, choice)
    todo = [r["scene"] for r in P.sections(folder(sess)) if r["episode"] == ep and r["scene"] in ns and not r["written"]]
    if todo:
        if credits.summary()["remaining"] <= 0:
            raise gr.Error("No credits left.")
        P.write_section(folder(sess), ep, todo,
                        on_progress=lambda i, n, s: progress(i / n, desc=f"Writing scene {s}: draft, check, acting…"))
    return layout_md(sess), section_cost_md(sess, choice), status_md(sess, ep, ns), badge()


def render_section(sess, choice, progress=gr.Progress()):
    if sess.startswith("example-"):
        raise gr.Error("The example never voices anything; upload your own story to render it.")
    ep, ns = parse_choice(sess, choice)
    rows = [r for r in P.sections(folder(sess)) if r["episode"] == ep and r["scene"] in ns]
    if not all(r["written"] for r in rows):
        raise gr.Error("Write this section first.")
    if not P.cast_report(folder(sess)) and not sess.startswith("example-"):
        raise gr.Error("Hold the auditions first, so every role has its voice.")
    if credits.summary()["remaining"] < sum(r["voice_cost"] for r in rows):
        raise gr.Error("Not enough credits left for this section.")
    out = P.render_section(folder(sess), ep, ns,
                           on_progress=lambda i, n: progress(i / n, desc=f"Voicing line {i} of {n}…"))
    return str(out), layout_md(sess), section_cost_md(sess, choice), badge()


# ---------- page ----------
CSS = """
.gradio-container{max-width:1100px!important}
#title h1{font-size:2.4rem;margin:0}
#layout{max-height:620px;overflow-y:auto;padding:4px 12px;border:1px solid var(--border-color-primary);border-radius:8px}
"""

with gr.Blocks(title="Shruti Natok") as app:
    sess = gr.State("")
    gr.Markdown("# শ্রুতি নাটক · Shruti Natok\nAny Bengali story into a directed, full-cast audio drama. "
                "Plan it first, then generate the sections you want.", elem_id="title")
    credit = gr.Markdown(badge())

    with gr.Row():
        with gr.Column(scale=3):
            upload = gr.File(label="Upload a story (.txt, .docx, .pdf, .jpg, .png · up to 100 pages)",
                             file_types=[".txt", ".docx", ".pdf", ".jpg", ".jpeg", ".png"], type="filepath")
            pasted = gr.Textbox(label="…or paste the story in Bengali", lines=6, max_lines=12)
        with gr.Column(scale=2):
            minutes = gr.Radio(LENGTHS, value="10", label="Total length of the drama (minutes)")
            rights = gr.Checkbox(label="This story is public domain or I have the rights to it")
            plan_note = gr.Markdown()
            plan_btn = gr.Button("Plan the drama", variant="primary")
            demo = gr.Button("See an example plan: Tagore's Postmaster (no credits)")

    with gr.Column(visible=False) as result:
        with gr.Row():
            with gr.Column(scale=2):
                layout = gr.Markdown(elem_id="layout")
                cast = gr.Markdown()
                audition_btn = gr.Button("Hold auditions")
            with gr.Column(scale=3):
                section = gr.Dropdown(label="Section to generate", choices=[])
                section_cost = gr.Markdown()
                with gr.Row():
                    write_btn = gr.Button("Write this section", variant="primary")
                    render_btn = gr.Button("Render this section")
                status = gr.Markdown()
                audio = gr.Audio(label="Your audio drama", type="filepath")

    outputs = [sess, layout, section, section_cost, status, result, credit, audio, cast]
    plan_btn.click(plan_drama, [upload, pasted, minutes, rights], outputs)
    demo.click(load_example, None, outputs)
    upload.change(reading_note, [upload, pasted], plan_note)
    pasted.change(reading_note, [upload, pasted], plan_note)
    section.change(pick_section, [sess, section], [section_cost, status])
    audition_btn.click(hold_auditions, sess, [cast, layout, credit])
    write_btn.click(write_section, [sess, section], [layout, section_cost, status, credit])
    render_btn.click(render_section, [sess, section], [audio, layout, section_cost, credit])

if __name__ == "__main__":
    app.launch(server_name="127.0.0.1", css=CSS, theme=gr.themes.Soft(primary_hue="red"))
