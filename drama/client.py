"""Shared Sarvam client. Reads SARVAM_API_KEY from the environment or .env; never prints it."""
import os
from functools import lru_cache
from pathlib import Path

from sarvamai import SarvamAI

ROOT = Path(__file__).resolve().parent.parent


def _load_env() -> None:
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


@lru_cache(maxsize=1)
def get_client() -> SarvamAI:
    _load_env()
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        raise SystemExit("SARVAM_API_KEY is not set. Add it to .env.")
    return SarvamAI(api_subscription_key=key)
