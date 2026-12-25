"""Download real recordings from Freesound for every sound effect (and optionally
music beds), CC0 licence only, into assets/freesound/. The mixer prefers these over
the synthesized pack. Credits go to assets/freesound/CREDITS.md.

Needs FREESOUND_API_KEY in .env (create one at https://freesound.org/apiv2/apply).

    .venv/bin/python tools/fetch_freesound.py            # SFX + stings that are missing
    .venv/bin/python tools/fetch_freesound.py --music    # also music beds
    .venv/bin/python tools/fetch_freesound.py --force    # re-fetch everything
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama import directions as d  # noqa: E402
from drama.client import _load_env  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "assets" / "freesound"
API = "https://freesound.org/apiv2/search/text/"

# name -> (search query, min seconds, max seconds)
LOOPS = {
    "rain": ("rain ambience", 20, 300), "heavy_rain": ("heavy rain storm", 20, 300),
    "wind": ("wind howling ambience", 20, 300), "night_insects": ("crickets night ambience", 20, 300),
    "river": ("river stream flowing", 20, 300), "sea": ("ocean waves shore", 20, 300),
    "forest_day": ("forest birds morning ambience", 20, 300),
    "village_morning": ("village morning birds rural india", 20, 300),
    "crowd_market": ("indian market crowd ambience", 20, 300),
    "train_moving": ("train interior moving clatter", 20, 300),
    "fireplace": ("fireplace crackling", 20, 300), "clock_ticking": ("clock ticking", 10, 120),
}
ONCE = {
    "thunder": ("thunder clap rumble", 3, 15), "door_creak": ("door creak wooden", 1, 6),
    "door_knock": ("knocking wooden door", 1, 5), "door_slam": ("wooden door slam close", 0.5, 4),
    "footsteps_wood": ("footsteps wooden floor walking", 2, 10),
    "footsteps_gravel": ("footsteps gravel walking", 2, 10),
    "anklet_bells": ("ghungroo anklet bells", 1, 10), "temple_bell": ("temple bell", 2, 15),
    "conch_shell": ("conch shell blow shankh", 2, 12), "dog_bark": ("dog barking distant", 1, 6),
    "owl": ("owl hoot", 1, 8), "horse_carriage": ("horse carriage cart", 3, 15),
    "train_whistle": ("steam train whistle", 1, 8), "glass_break": ("glass break shatter", 0.5, 5),
    "scream_distant": ("woman scream distant", 1, 6), "laugh_distant": ("evil laugh echo", 1, 8),
    "paper_rustle": ("paper rustle", 0.5, 4), "match_strike": ("match strike", 0.5, 4),
    "water_splash": ("water splash", 0.5, 5), "heartbeat": ("heartbeat slow", 3, 15),
    "distant_song": ("woman humming eerie", 3, 20), "ghost_whisper": ("ghost whisper", 1, 10),
}
STINGS = {
    "suspense_hit": ("suspense hit cinematic", 1, 8), "shock_hit": ("horror stinger", 1, 6),
    "reveal_hit": ("cinematic reveal riser hit", 1, 10), "sad_chord": ("sad piano chord", 1, 10),
    "comic_hit": ("cartoon boing", 0.3, 3),
}
HUMAN = {  # small human sounds placed between lines (breaths, sighs, soft laughs)
    "breath_female": ("woman inhale", 0.2, 3), "breath_male": ("man inhale", 0.2, 3),
    "sigh_female": ("woman sigh", 0.3, 4), "sigh_male": ("male sigh", 0.4, 3),
    "laugh_female": ("giggle", 0.3, 4), "laugh_male": ("chuckle", 0.3, 4),
}
MUSIC = {
    "intro_theme": ("sitar melody", 30, 400), "suspense": ("dark suspense ambient drone", 30, 400),
    "eerie": ("eerie horror ambience drone", 30, 400), "melancholy": ("sad ambient piano", 30, 400),
    "romantic": ("romantic flute melody", 30, 400), "pastoral": ("bansuri flute", 30, 400),
    "tense_chase": ("tense action percussion loop", 20, 400), "mystery": ("mystery ambient music", 30, 400),
    "playful": ("playful ukulele", 20, 400), "festive": ("dhol drum", 20, 400),
    "warm_resolution": ("warm ambient pad hopeful", 30, 400),
}


# Results whose title contains these don't fit a story set in old Bengal.
AVOID = ("heel", "gun", "shot", "car ", "phone", "electr", "synth", "robot", "laser", "wind",
         "ghost", "horror", "zombie", "monster", "evil", "creepy", "scary", "demon")


def search(key: str, query: str, lo: float, hi: float) -> dict | None:
    params = {
        "query": query,
        "filter": f'license:"Creative Commons 0" duration:[{lo} TO {hi}]',
        "fields": "id,name,username,license,duration,previews,num_downloads,avg_rating,url",
        "sort": "downloads_desc",
        "page_size": 15,
        "token": key,
    }
    with urllib.request.urlopen(f"{API}?{urllib.parse.urlencode(params)}", timeout=30) as r:
        results = json.load(r).get("results", [])
    ok = [r for r in results
          if not any(w in r["name"].lower() for w in AVOID if w not in query.lower())]
    return ok[0] if ok else None


def main(args: list[str]) -> None:
    _load_env()
    key = os.environ.get("FREESOUND_API_KEY")
    if not key:
        raise SystemExit("FREESOUND_API_KEY is not set. Create one at https://freesound.org/apiv2/apply "
                         "and add it to .env.")
    wanted = [("sfx", LOOPS), ("sfx", ONCE), ("stings", STINGS), ("human", HUMAN)] + \
        ([("music", MUSIC)] if "--music" in args else [])
    credits_file = OUT / "credits.json"
    credits = json.loads(credits_file.read_text()) if credits_file.exists() else {}
    for category, table in wanted:
        for name, (query, lo, hi) in table.items():
            dest = OUT / category / f"{name}.mp3"
            if dest.exists() and "--force" not in args:
                continue
            try:
                hit = search(key, query, lo, hi)
            except Exception as e:
                print(f"  ✗ {name}: search failed ({e})")
                continue
            if not hit:
                print(f"  – {name}: no CC0 match for '{query}' (keeping the synthesized sound)")
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(hit["previews"]["preview-hq-mp3"], dest)
            credits[f"{category}/{name}"] = {k: hit[k] for k in ("name", "username", "url", "license", "duration")}
            print(f"  ✓ {category}/{name}: “{hit['name']}” by {hit['username']} ({hit['duration']:.0f}s)")
    credits_file.write_text(json.dumps(credits, ensure_ascii=False, indent=1))
    (OUT / "CREDITS.md").write_text(
        "# Freesound credits\n\nAll sounds are CC0 (public domain); credit is a courtesy.\n\n"
        + "\n".join(f"- `{k}`: [{v['name']}]({v['url']}) by {v['username']}" for k, v in sorted(credits.items()))
        + "\n", encoding="utf-8")
    print(f"Done. Credits: {OUT / 'CREDITS.md'}")


if __name__ == "__main__":
    main(sys.argv[1:])
