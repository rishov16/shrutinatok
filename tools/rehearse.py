"""Improvised rehearsal with Sarvam Voice Agents (Tests API).

The Ratan agent (docs/ratan_agent.md, created in the dashboard) improvises against a simulated
user who plays the Postmaster, following the scene's beats in Tagore's order. The transcript
becomes a screenplay that can go through the acting pass, voicing and mixing like any scene.
One simulated run costs ₹2 (Voice Agents pricing).

    .venv/bin/python tools/rehearse.py setup      # create the suite and test case (free)
    .venv/bin/python tools/rehearse.py run        # one simulated run (₹2), saves transcript + script
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama import credits  # noqa: E402
from drama.client import _load_env  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "out" / "rehearsal"
STATE = OUT / "state.json"
BASE = "https://apps.sarvam.ai/api/evals/v1"
RUN_COST = 2.0

POSTMASTER_BRIEF = """You are the young Postmaster from Rabindranath Tagore's story "Postmaster", \
a lonely educated young man from Calcutta posted to the village of Ulapur. Speak ONLY in natural spoken \
(chalit) Bengali of the late 1800s, gently, in one or two short sentences per turn. You call the \
girl Ratan "তুই" and speak to her with lazy warmth and a touch of loneliness. Never use English.

It is a monsoon evening. You have just called "রতন!" and she has answered from the kitchen. Follow \
these beats IN ORDER, one or two turns each, reacting naturally to what she says:
1. Ask what she is doing; when she says she must light the kitchen fire, tell her the kitchen can \
wait — "একবার তামাকটা সেজে দে তো".
2. When she brings the tobacco, ask gently: "আচ্ছা রতন, তোর মাকে মনে পড়ে?"
3. Ask what she remembers of her father.
4. Ask if she had anyone else (a brother or sister).
5. Share your own homesickness: your mother, your elder sister and your younger brother at home in \
Calcutta, and how alone you feel here.
6. Answer her questions about them warmly, then end the conversation softly: say it is late and \
she should go and light the fire now."""

EXPECTED = [
    ("Stays Ratan", "The agent speaks as Ratan throughout, in Bengali, and never mentions being an AI or assistant."),
    ("Calls him দাদাবাবু", "The agent addresses the Postmaster as দাদাবাবু (or বাবু at the very first reply)."),
    ("Father more than mother", "When asked about her mother, the agent says she remembers her only a little and that her father loved her more."),
    ("Younger brother and the fishing game", "The agent mentions a younger brother and playing at fishing with a broken branch by a pond on a rainy day."),
    ("Adopts his family", "When he talks about his family, the agent refers to them warmly as মা, দিদি, দাদা."),
    ("No invented facts", "The agent does not invent names, relatives or events beyond those above."),
]


def env() -> dict:
    _load_env()
    need = ["SARVAM_ORG_ID", "SARVAM_WORKSPACE_ID", "RATAN_APP_ID", "RATAN_APP_VERSION"]
    missing = [k for k in need if not os.environ.get(k)]
    key = os.environ.get("VOICE_AGENTS_API_KEY") or os.environ.get("SARVAM_API_KEY")
    if missing or not key:
        raise SystemExit("Missing in .env: " + ", ".join(missing + ([] if key else ["VOICE_AGENTS_API_KEY"]))
                         + ". See docs/ratan_agent.md.")
    return {k: os.environ[k] for k in need} | {"key": key}


def call(e: dict, method: str, path: str, body: dict | None = None) -> dict:
    url = f"{BASE}/{e['SARVAM_ORG_ID']}/{e['SARVAM_WORKSPACE_ID']}/{path}"
    for attempt in range(6):
        req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None,
                                     headers={"X-API-Key": e["key"], "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as err:
            if err.code == 429 and method == "GET":   # never retry a POST: a run is billed once
                time.sleep(30 * (attempt + 1))
                continue
            raise SystemExit(f"Voice Agents API {err.code}: {err.read().decode()[:400]}")
    raise SystemExit("Voice Agents API: still rate-limited after several waits")


def setup() -> None:
    e = env()
    OUT.mkdir(parents=True, exist_ok=True)
    suite = call(e, "POST", "test-suites", {
        "name": "Postmaster rehearsal: scene 1", "app_id": e["RATAN_APP_ID"],
        "description": "Ratan improvises against a simulated Postmaster, following Tagore's scene beats.",
        "test_cases": [{"name": "Scene 1: the evening talk", "category": "Rehearsal",
                        "user_scenario": POSTMASTER_BRIEF, "max_turns": 16,
                        "expected_behaviors": [{"name": n, "description": d} for n, d in EXPECTED]}],
    })
    sid = suite["test_suite_id"]
    got = call(e, "GET", f"test-suites/{sid}")
    tcid = (got.get("test_cases") or [{}])[0].get("test_case_id")
    STATE.write_text(json.dumps({"test_suite_id": sid, "test_case_id": tcid}, indent=1))
    print(f"Suite {sid}, test case {tcid} created. Nothing billed yet.")


def run() -> None:
    e = env()
    st = json.loads(STATE.read_text())
    r = call(e, "POST", f"test-suites/{st['test_suite_id']}/test-cases/{st['test_case_id']}/runs",
             {"app_id": e["RATAN_APP_ID"], "app_version": int(e["RATAN_APP_VERSION"]), "frequency": 1,
              "run_name": f"rehearsal {time.strftime('%H:%M')}", "on_end_eval": True})
    credits.record("voice_agents", RUN_COST, "simulated rehearsal run")
    run_id = r["run_id"]
    print(f"Run {run_id} started (₹{RUN_COST:.0f}). Waiting…")
    while True:
        s = call(e, "GET", f"test-suites/{st['test_suite_id']}/runs/{run_id}")
        if s.get("status") in ("completed", "failed"):
            break
        time.sleep(30)
    res = call(e, "GET", f"test-suites/{st['test_suite_id']}/runs/{run_id}/test-cases/{st['test_case_id']}")
    (OUT / f"run_{run_id}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    ex = res["executions"][0]
    lines = ["POSTMASTER (hushed): রতন!"]
    for turn in ex.get("transcript", []):
        who = "RATAN" if turn["role"] == "assistant" else "POSTMASTER"
        text = " ".join(turn["content"].split())
        if text:
            lines.append(f"{who} (neutral): {text}")
    (OUT / "script.txt").write_text("\n".join(lines))
    print("\n".join(lines))
    print("\nJudge:")
    for b in ex.get("evaluation_results", []):
        print(f"  {b.get('verdict')}: {b.get('name')} — {b.get('reasoning', '')[:140]}")
    print(credits.line())


if __name__ == "__main__":
    {"setup": setup, "run": run}[sys.argv[1]]()
