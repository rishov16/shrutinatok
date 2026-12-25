"""Model bake-off on a real story, through Sarvam's Token Factory.

    .venv/bin/python tools/bakeoff.py bible out/postmaster      # round 1: story bible
    .venv/bin/python tools/bakeoff.py scene out/postmaster 4    # round 2: write scene 4 from the chosen bible
Outputs go to <dir>/bakeoff/. Every call is logged in the credit ledger.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama import bible as B, credits, script as S  # noqa: E402
from drama.llm import _extract_json, chat  # noqa: E402

MODELS = ["sarvam-105b", "gemma4", "glm5.3", "glm5.3-flash", "deepseekv4.1-flash-1214",
          "deepseekv4.1-flash-1017-interactive", "qwen38-27b", "deepseekv4-pro", "kimi-k3.1-pro"]


def bible_round(d: Path, minutes: int = 10) -> None:
    story = (d / "story.txt").read_text()
    n = B.SCENES_FOR_MINUTES[minutes]
    user = (f"Target length: about {minutes} minutes, in exactly {n} scenes.\n\n"
            f"Return ONLY one JSON object (no markdown) that follows this JSON Schema:\n"
            f"{json.dumps(B.SCHEMA, ensure_ascii=False)}\n\nSTORY:\n<<<\n{story}\n>>>")

    def run(model):
        t = time.time()
        try:
            text, finish = chat(model, B.SYSTEM, user, thinking="light", temperature=0.4,
                                note=f"bakeoff bible", timeout=240)
            data = _extract_json(text)
            (d / "bakeoff" / f"bible_{model}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
            return model, f"{time.time() - t:4.0f}s finish={finish} chars={len(data.get('characters', []))} scenes={len(data.get('scenes', []))}"
        except Exception as e:
            return model, f"FAILED {str(e)[:150]}"

    (d / "bakeoff").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(5) as ex:
        for model, msg in ex.map(run, MODELS):
            print(f"{model:38} {msg}")


def scene_round(d: Path, scene_n: int, bible_file: str = "bible.json") -> None:
    bible = json.loads((d / bible_file).read_text())
    cap = {}

    def capture(system, user, **k):
        cap["user"] = user
        return ""
    real, S.ask_text = S.ask_text, capture
    try:
        S.write_scene(bible, scene_n)
    except Exception:
        pass
    S.ask_text = real

    def run(model):
        t = time.time()
        try:
            text, finish = chat(model, S.SYSTEM, cap["user"], thinking="off", temperature=0.8,
                                note=f"bakeoff scene {scene_n}", timeout=240)
            events = S.clean_events(S.parse(text), bible)
            (d / "bakeoff" / f"scene{scene_n}_{model}.txt").write_text(S.to_text(events))
            lines = sum(e["type"] == "line" for e in events)
            return model, f"{time.time() - t:4.0f}s finish={finish} lines={lines} spoken={S.spoken_chars(events)}"
        except Exception as e:
            return model, f"FAILED {str(e)[:150]}"

    with ThreadPoolExecutor(5) as ex:
        for model, msg in ex.map(run, [m for m in MODELS if m not in ("deepseekv4-pro", "kimi-k3.1-pro")]):
            print(f"{model:38} {msg}")


if __name__ == "__main__":
    mode, folder = sys.argv[1], Path(sys.argv[2])
    if mode == "bible":
        bible_round(folder)
    else:
        scene_round(folder, int(sys.argv[3]), *(sys.argv[4:5]))
    print(credits.line())
