"""The fixed direction vocabulary. The scriptwriter may only use these names,
so the mixer can always perform the script. Each name maps to a file in assets/."""

MUSIC_TRACKS = [
    "intro_theme",      # signature opening / closing
    "suspense",
    "eerie",            # ghostly, supernatural
    "melancholy",
    "romantic",
    "pastoral",         # village, river, calm countryside
    "tense_chase",
    "mystery",          # detective, investigation
    "playful",          # comedy, children's tales
    "festive",
    "warm_resolution",  # endings
]

STINGS = ["suspense_hit", "shock_hit", "reveal_hit", "sad_chord", "comic_hit"]

SFX_LOOPS = [
    "rain", "heavy_rain", "wind", "night_insects", "river", "sea", "forest_day",
    "village_morning", "crowd_market", "train_moving", "fireplace", "clock_ticking",
]

SFX_ONCE = [
    "thunder", "door_creak", "door_knock", "door_slam", "footsteps_wood", "footsteps_gravel",
    "anklet_bells", "temple_bell", "conch_shell", "dog_bark", "owl", "horse_carriage",
    "train_whistle", "glass_break", "scream_distant", "laugh_distant", "paper_rustle",
    "match_strike", "water_splash", "heartbeat", "distant_song", "ghost_whisper",
]

EMOTIONS = [
    "neutral", "hushed", "whisper", "scared", "angry", "shout", "tender",
    "sad", "laughing", "sly", "distant", "excited", "weary",
    # finer shades for the acting pass (each belongs to one of the families above, for the mixer)
    "wistful", "longing", "anxious", "pleading", "proud", "shy", "teasing", "amused", "joyful",
    "relieved", "resigned", "bitter", "stern", "coaxing", "awed", "feverish",
]
# The mixer (breaths, sighs, gaps, levels) thinks in the thirteen base emotions.
EMOTION_FAMILY = {
    "wistful": "tender", "longing": "tender", "coaxing": "tender", "shy": "hushed", "awed": "hushed",
    "anxious": "scared", "pleading": "sad", "resigned": "weary", "feverish": "weary", "bitter": "angry",
    "stern": "angry", "proud": "excited", "joyful": "excited", "relieved": "tender", "teasing": "sly",
    "amused": "laughing",
}


def family(emotion: str) -> str:
    return EMOTION_FAMILY.get(emotion, emotion)

LEVELS = ["bed", "low", "mid", "full"]

MUSIC_ACTIONS = ["start", "swell", "duck", "unduck", "sting", "crossfade", "fade_out", "stop"]
SFX_ACTIONS = ["once", "loop", "stop"]

GENRES = ["ghost", "thriller", "detective", "romance", "social_drama", "comedy",
          "folk_tale", "adventure", "tragedy", "childrens"]

AGE_GROUPS = ["child", "young", "adult", "middle_aged", "elderly"]
GENDERS = ["male", "female"]

# Bengali spoken-character rate, used to size scenes for a target duration.
# Measured by tools/audition.py on 2026-12-25 (40 voices).
CHARS_PER_SECOND = 11.5
