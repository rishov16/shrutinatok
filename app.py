"""Shruti Natok web app: plan a drama from any Bengali story, then generate the sections you choose.

    .venv/bin/python app.py      # then open http://127.0.0.1:7860

1. Upload a story and choose the total length. "Plan the drama" reads and understands it and lays
   it out as episodes and scenes, with the time and cost of each.
2. Choose a section (one scene or a whole episode) and press "Make this section". Everything else
   happens behind the scenes: the script is written from the original and directed, phrase by phrase, in one pass (Sarvam 105B); the
   first time, the voices are cast at auditions (Gemini); then it is voiced and edited in Remotion.
   The cost is shown on the page first.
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
EXAMPLE_AUDIO = ROOT / "examples" / "postmaster" / "scene1_excerpt.mp3"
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
            out.append(f"- Scene {r['scene']}: **{r['title']}** · {r['minutes']} min · about ₹{r['write_cost'] + r['voice_cost']:.2f}  \n"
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
    if sess.startswith("example-"):
        return "**The example:** Tagore's *Postmaster*. The opening of scene 1 plays below."
    ep, ns = parse_choice(sess, choice)
    c = P.make_cost(folder(sess), ep, ns)
    if P.section_audio(folder(sess), ep, ns).exists():
        return f"**This section:** {c['scenes']} scene(s), about {c['minutes']:.0f} min · already made; it plays below."
    return (f"**This section:** {c['scenes']} scene(s), about {c['minutes']:.0f} min · about ₹{c['total']:.2f}"
            + (f" (includes casting the voices, once per story: up to ₹{c['cast']:.2f})" if c["cast"] else "")
            + " · at most; it is often less")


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


def views(sess: str):
    choices = section_choices(sess)
    first = choices[1] if len(choices) > 1 else choices[0]
    return (sess, layout_md(sess), gr.update(choices=choices, value=first), section_cost_md(sess, first),
            gr.update(visible=True), badge(), audio_for(sess, first))


def audio_for(sess: str, choice: str):
    if sess.startswith("example-"):
        return str(EXAMPLE_AUDIO)
    ep, ns = parse_choice(sess, choice)
    out = P.section_audio(folder(sess), ep, ns)
    return str(out) if out.exists() else None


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
    return section_cost_md(sess, choice), audio_for(sess, choice)


def make_section(sess, choice, progress=gr.Progress()):
    if sess.startswith("example-"):
        raise gr.Error("The example's opening scene plays below; upload your own story to make new sections.")
    ep, ns = parse_choice(sess, choice)
    if not P.section_audio(folder(sess), ep, ns).exists():
        if credits.summary()["remaining"] < P.make_cost(folder(sess), ep, ns)["total"]:
            raise gr.Error("Not enough credits left for this section.")
        P.make_section(folder(sess), ep, ns, on_progress=lambda f, msg: progress(f, desc=msg))
    return audio_for(sess, choice), layout_md(sess), section_cost_md(sess, choice), badge()


# ---------- page ----------
# The look follows Sarvam AI's (sarvam.ai), whose models and voices the app runs on: an off-white
# canvas, an orange sun with an indigo halo, light display type with tight tracking, hairline cards
# and pill buttons. Colours are Sarvam's palette; fonts are free stand-ins for their licensed faces.
# Sarvam's logo is never used.
THEME = gr.themes.Base(
    primary_hue=gr.themes.colors.indigo, neutral_hue=gr.themes.colors.gray,
    font=[gr.themes.GoogleFont("Figtree"), gr.themes.GoogleFont("Hind Siliguri"), "sans-serif"],
    font_mono=[gr.themes.GoogleFont("DM Mono"), "monospace"],
    radius_size=gr.themes.sizes.radius_lg,
).set(
    body_background_fill="#fcfcfc", body_text_color="#1f1f1f", body_text_color_subdued="#666666",
    background_fill_primary="#ffffff", background_fill_secondary="#f5f5f5",
    border_color_primary="#e6e6e6", border_color_accent="#a7c0f1", color_accent="#4250d5", color_accent_soft="#e8effc",
    link_text_color="#3333cc", link_text_color_hover="#212191", link_text_color_visited="#3333cc",
    block_background_fill="#ffffff", block_border_color="#e6e6e6", block_border_width="1px", block_radius="22px",
    block_shadow="0 10px 40px rgba(20,20,60,0.05)", block_label_text_color="#666666", block_title_text_color="#1f1f1f",
    input_background_fill="#ffffff", input_border_color="#e6e6e6", input_radius="14px",
    input_border_color_focus="#a7c0f1", input_shadow_focus="0 0 0 3px #e8effc",
    checkbox_background_color_selected="#4250d5", checkbox_border_color_selected="#4250d5",
    checkbox_label_background_fill_selected="#e8effc", checkbox_label_border_color_selected="#a7c0f1",
    checkbox_label_text_color_selected="#212191",
    button_large_radius="999px", button_small_radius="999px",
    button_primary_background_fill="#1e2033", button_primary_background_fill_hover="#141414",
    button_primary_text_color="#ffffff", button_primary_border_color="#1e2033",
    button_secondary_background_fill="#f5f5f5", button_secondary_background_fill_hover="#f0f0f0",
    button_secondary_text_color="#1f1f1f", button_secondary_border_color="#e6e6e6",
    slider_color="#4250d5",
)

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500&family=Anek+Bangla:wght@400;500&display=swap');
.gradio-container{max-width:1120px!important}
#hero{position:relative;text-align:center;padding:72px 16px 36px;overflow:hidden;border-radius:28px;margin-bottom:8px}
#hero:before{content:"";position:absolute;left:50%;top:-330px;width:900px;height:640px;transform:translateX(-50%);z-index:0;
  border-radius:50%;filter:blur(30px);
  background:radial-gradient(circle,#f9730c 0%,#f9730c 26%,#ffb053 38%,#bed2ff 52%,#e8effc 62%,rgba(252,252,252,0) 72%)}
#hero>*{position:relative;z-index:1}
#hero .eyebrow{font-family:'DM Mono',monospace;font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:#212191;
  display:inline-block;padding-bottom:6px;border-bottom:1px solid #d2dff9}
#hero h1{font-family:'Instrument Sans','Anek Bangla',sans-serif;font-weight:400;font-size:56px;letter-spacing:-0.025em;
  line-height:1.05;color:#1f1f1f;margin:18px 0 10px}
#hero h1 .bn{font-family:'Anek Bangla',sans-serif;font-weight:500}
#hero p{font-size:18px;color:#3d3d3d;max-width:640px;margin:0 auto}
#hero .powered{display:inline-block;margin-top:20px;font-size:13px;color:#666;border:1px solid #e6e6e6;background:#fff;
  border-radius:999px;padding:6px 14px}
#credit{text-align:center;color:#666}
#layout{max-height:620px;overflow-y:auto;padding:4px 14px;border:1px solid #e6e6e6;border-radius:22px;background:#fff}
#layout h3,#layout h4{font-family:'Instrument Sans','Anek Bangla',sans-serif;font-weight:500;letter-spacing:-0.01em}
button.primary,button.secondary{font-weight:500!important}
"""

HERO = """<div id="hero">
  <div class="eyebrow">Audio drama from any Bengali story</div>
  <h1><span class="bn">শ্রুতি নাটক</span> · Shruti Natok</h1>
  <p>Upload a story and choose its length. Shruti Natok plans it as episodes and scenes; pick a section and it is written, cast, voiced and edited for you.</p>
  <div class="powered">Powered by Sarvam AI</div>
</div>"""

with gr.Blocks(title="Shruti Natok") as app:
    sess = gr.State("")
    gr.HTML(HERO)
    credit = gr.Markdown(badge(), elem_id="credit")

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
            demo = gr.Button("See an example: Tagore's Postmaster (no credits)")

    with gr.Column(visible=False) as result:
        with gr.Row():
            with gr.Column(scale=2):
                layout = gr.Markdown(elem_id="layout")
            with gr.Column(scale=3):
                section = gr.Dropdown(label="Section to make", choices=[])
                section_cost = gr.Markdown()
                make_btn = gr.Button("Make this section", variant="primary")
                audio = gr.Audio(label="Your audio drama", type="filepath")

    outputs = [sess, layout, section, section_cost, result, credit, audio]
    plan_btn.click(plan_drama, [upload, pasted, minutes, rights], outputs)
    demo.click(load_example, None, outputs)
    upload.change(reading_note, [upload, pasted], plan_note)
    pasted.change(reading_note, [upload, pasted], plan_note)
    section.change(pick_section, [sess, section], [section_cost, audio])
    make_btn.click(make_section, [sess, section], [audio, layout, section_cost, credit])


if __name__ == "__main__":
    app.launch(server_name="127.0.0.1", css=CSS, theme=THEME)
