"""Hold auditions for a planned story: audition lines, every candidate recorded, Gemini casts.

    .venv/bin/python tools/auditions.py out/sessions/<id>        # a folder made by "Plan the drama"
Shows the estimate and stops unless --yes is given.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama import credits  # noqa: E402
from drama import plan as P  # noqa: E402


def main(args: list[str]) -> None:
    d = Path(next(a for a in args if not a.startswith("--")))
    est = P.audition_estimate(d)
    print(f"Auditions cost about ₹{est:.2f} · {credits.line()}")
    if "--yes" not in args:
        raise SystemExit("Add --yes to hold them.")
    rep = P.hold_auditions(d)
    for role, take in rep["chosen"].items():
        sc = rep["scores"].get(take, {})
        print(f"  {role:12} → {take.split(':', 1)[1]:32} fit {sc.get('fit')}  natural {sc.get('natural')}  "
              f"bengali {sc.get('bengali')} | {rep['notes'].get(role, '')}")
    print(credits.line())


if __name__ == "__main__":
    main(sys.argv[1:])
