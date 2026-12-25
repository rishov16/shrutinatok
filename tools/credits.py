"""Show hackathon credit spend and what's left per day.

    .venv/bin/python tools/credits.py                 # summary
    .venv/bin/python tools/credits.py --set-balance 970   # correct to the dashboard figure
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drama import credits  # noqa: E402


def main(args: list[str]) -> None:
    if "--set-balance" in args:
        actual = float(args[args.index("--set-balance") + 1])
        diff = credits.summary()["remaining"] - actual
        credits.record("adjustment", diff, f"matched dashboard balance {actual}")
        print(f"Adjusted by ₹{diff:+.2f} to match the dashboard.")
    s = credits.summary()
    print(f"Budget ₹{s['budget']:.0f} · spent ₹{s['spent']:.2f} · left ₹{s['remaining']:.2f}")
    print(f"Today: ₹{s['spent_today']:.2f} of a ₹{s['today_allowance']:.0f} allowance "
          f"({s['days_left']} hackathon days left, incl. today)")
    print("By kind: " + ", ".join(f"{k} ₹{v:.2f}" for k, v in sorted(s["by_kind"].items())))
    print("By day:  " + ", ".join(f"{k} ₹{v:.2f}" for k, v in sorted(s["by_day"].items())))


if __name__ == "__main__":
    main(sys.argv[1:])
