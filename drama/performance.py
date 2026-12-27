"""The acting pass: the director reads a whole scene and marks how every line is performed.

Bulbul takes no written acting notes, so each mark is translated into what it does take:
pace, loudness and expressiveness (temperature), plus the pause before the line and the
line's punctuation (commas, "…", "!" and "?"; never the words). Pitch is never shifted: in a
side-by-side test it made questions fall flat.

Continuity: a character's performance can only change gradually from one of their lines to the
next, unless the director marks a deliberate turn (a shock, an outburst, a breakdown).
"""
import json
import re

from . import directions as d
from .llm import chat

ACTING_MODEL = "glm5.3"

# Fine scales: each name is a step an actor would recognise; the numbers are what Bulbul takes.
PACE = {"lingering": 0.82, "slow": 0.87, "unhurried": 0.92, "measured": 0.96, "normal": 1.0,
        "quick": 1.05, "brisk": 1.09, "fast": 1.14, "rushed": 1.2}
VOLUME = {"whisper": 0.55, "hushed": 0.68, "soft": 0.8, "gentle": 0.9, "normal": 1.0,
          "firm": 1.15, "raised": 1.3, "loud": 1.55, "shout": 1.8}
EXPRESSION = {"flat": 0.42, "restrained": 0.52, "contained": 0.6, "natural": 0.68, "warm": 0.75,
              "expressive": 0.82, "vivid": 0.9, "heightened": 0.97}
STEP = {"pace": 0.12, "loudness": 0.5, "temperature": 0.18}   # largest change between a character's lines
MAX_PHRASES = 10   # cues almost word by word, as a theatre director gives them

CHUNK = 5    # lines marked per call (near word-level cues make many rows); the director always reads the whole scene
# Words an actor may add to carry emotion the TTS can't be told about (interjections, tone particles).
PERF_WORDS = ["আহা", "আহ", "উঃ", "উফ", "ইস", "ওমা", "ও", "হুম", "আচ্ছা", "আরে", "এ্যাই", "এই", "হায়", "বাবা",
              "তো", "রে", "গো", "গা", "না", "কি", "যে", "ই", "বুঝি", "বইকি", "হ্যাঁ", "উঁহু", "ইশ"]
MAX_ADDED = 2
MAX_ECHOES, ECHO_WORDS = 2, 4   # a phrase said again right after itself, for emphasis

# Six worked examples, written for this prompt (not from any story the company adapts). The code
# checks them against its own rules at import, so an example can never teach a mistake.
EXAMPLES = [
    {"title": "Storm night: a mother waits for her son",
     "lines": [("NARRATOR", "neutral", "বাইরে তখন ঝড় উঠেছে। মা বারবার দরজার দিকে তাকাচ্ছেন।"),
               ("MOTHER", "anxious", "খোকা এখনও ফিরল না… এত রাত হল, কোথায় গেল ছেলেটা?"),
               ("NARRATOR", "neutral", "হঠাৎ দরজায় টোকা।"),
               ("SON", "scared", "মা, আমি… দরজা খোলো, মা!"),
               ("MOTHER", "angry", "কোথায় ছিলি এতক্ষণ? জানিস, আমি কত ভয় পেয়েছিলাম!"),
               ("SON", "pleading", "নদীর ধারে বাছুরটা আটকে গিয়েছিল, মা। ওকে ফেলে আসতে পারলাম না।"),
               ("MOTHER", "tender", "পাগল ছেলে আমার। আয়, ভেজা জামাটা ছাড়।")],
     "marks": """ARC: 1-2 dread building ; 3-4 a jolt of fear ; 5 relief bursting out as anger ; 6-7 anger melting into tenderness
1.1 | anxious | 3 | unhurried | soft | contained | 600 | no | storyteller leaning in; the storm outside | বাইরে তখন ঝড় উঠেছে।
1.2 | anxious | 3 | slow | hushed | warm | 350 | no | the fear inside; her glances, one after another | মা বারবার, দরজার দিকে তাকাচ্ছেন।
2.1 | anxious | 3 | slow | hushed | warm | 700 | no | to herself, the thought trails off | খোকা এখনও ফিরল না…
2.2 | anxious | 4 | quick | normal | expressive | 200 | no | the worry spills over into a real question | এত রাত হল, কোথায় গেল ছেলেটা?
3 | hushed | 3 | quick | soft | contained | 1100 | yes | a held silence, then the knock lands | হঠাৎ, দরজায় টোকা।
4.1 | scared | 4 | fast | raised | vivid | 150 | yes | a cry through the door | মা,
4.2 | scared | 4 | rushed | soft | expressive | 80 | no | breathless, the word half swallowed | আমি…
4.3 | scared | 5 | fast | loud | heightened | 100 | no | urgent, the voice cracks upward on "মা" | দরজা খোলো, মা!
5.1 | angry | 4 | brisk | loud | vivid | 300 | yes | relief exploding as anger | কোথায় ছিলি এতক্ষণ?
5.2 | anxious | 4 | quick | raised | expressive | 250 | no | the fear underneath shows through | জানিস, আমি কত ভয় পেয়েছিলাম!
6.1 | pleading | 3 | measured | gentle | warm | 500 | yes | the fright is over; guilty, explaining carefully | নদীর ধারে বাছুরটা আটকে গিয়েছিল, মা।
6.2 | proud | 2 | unhurried | soft | warm | 300 | no | quietly sure he did the right thing | ওকে ফেলে আসতে পারলাম না।
7.1 | tender | 3 | slow | soft | warm | 1000 | yes | the anger is gone; love, almost a sigh | আহা, পাগল ছেলে আমার।
7.2 | coaxing | 2 | measured | gentle | natural | 300 | no | practical mothering again | আয়, ভেজা জামাটা ছাড়।"""},
    {"title": "A spring fair: two friends tease each other",
     "lines": [("NARRATOR", "joyful", "চৈত্রের মেলা। চারদিকে বাঁশির সুর, নাগরদোলার ক্যাঁচক্যাঁচ।"),
               ("MINU", "teasing", "কী রে বিশু, আবার জিলিপির দোকানে দাঁড়িয়ে?"),
               ("BISHU", "shy", "না… মানে, শুধু দেখছিলাম।"),
               ("MINU", "laughing", "শুধু দেখছিলি! মুখে তো রস লেগে আছে।"),
               ("BISHU", "amused", "একটা খেয়েছি। তুইও খাবি?")],
     "marks": """ARC: 1 festive bustle ; 2-4 teasing banter ; 5 caught out, giving in with a grin
1 | joyful | 3 | quick | normal | vivid | 400 | no | a bright storyteller with the fair all around | চৈত্রের মেলা। চারদিকে বাঁশির সুর, নাগরদোলার ক্যাঁচক্যাঁচ।
2 | teasing | 3 | brisk | firm | vivid | 300 | no | catching him red-handed and enjoying it | কী রে বিশু, আবার জিলিপির দোকানে দাঁড়িয়ে?
3.1 | shy | 3 | slow | soft | contained | 250 | no | caught; stalling for time | না… মানে,
3.2 | shy | 2 | quick | gentle | natural | 100 | no | a weak excuse, rushed out | শুধু দেখছিলাম।
4 | laughing | 4 | brisk | raised | heightened | 150 | no | can't hold the laugh in | ওমা, শুধু দেখছিলি! মুখে তো রস লেগে আছে।
5.1 | amused | 3 | measured | gentle | warm | 400 | yes | gives in with a grin | আচ্ছা, একটা খেয়েছি।
5.2 | joyful | 3 | quick | normal | expressive | 150 | no | generous, lifting at the end | তুইও খাবি?"""},
    {"title": "An old mansion at night: narration in breath groups",
     "lines": [("NARRATOR", "hushed", "পুরোনো জমিদারবাড়ির দালানে তখন একটাও আলো জ্বলছে না, শুধু জানলার ফাঁক দিয়ে চাঁদের আলো এসে পড়েছে মেঝের উপর।"),
               ("NARRATOR", "scared", "হঠাৎ, উপরের ঘর থেকে একটা শব্দ এল, যেন কেউ খুব ধীরে ধীরে চেয়ার টানছে।"),
               ("GOPAL", "scared", "কে? কে ওখানে? সাড়া দাও বলছি!"),
               ("NARRATOR", "hushed", "কোনো উত্তর এল না।")],
     "marks": """ARC: 1 stillness ; 2 dread creeping in ; 3 fear dressed up as courage ; 4 silence
1.1 | hushed | 2 | slow | soft | contained | 800 | no | stillness; the storyteller lowers his voice | পুরোনো জমিদারবাড়ির দালানে,
1.2 | hushed | 2 | slow | hushed | contained | 60 | no | the same breath: not one light | তখন একটাও আলো জ্বলছে না,
1.3 | awed | 2 | lingering | soft | warm | 300 | no | the moonlight, almost beautiful | শুধু জানলার ফাঁক দিয়ে চাঁদের আলো এসে পড়েছে মেঝের উপর।
2.1 | anxious | 3 | quick | gentle | expressive | 700 | yes | a sudden alert | হঠাৎ,
2.2 | anxious | 3 | measured | soft | contained | 150 | no | listening hard | উপরের ঘর থেকে একটা শব্দ এল,
2.3 | scared | 4 | lingering | hushed | warm | 200 | no | drawing the words out like the chair | যেন কেউ খুব… ধীরে ধীরে চেয়ার টানছে।
3.1 | scared | 4 | quick | firm | vivid | 600 | yes | startled, the voice too high | কে?
3.2 | scared | 4 | brisk | raised | vivid | 200 | no | peering into the dark | কে ওখানে?
3.3 | stern | 4 | measured | loud | expressive | 250 | no | false courage, each word placed | সাড়া দাও বলছি!
4 | hushed | 2 | slow | hushed | restrained | 1500 | no | the longest silence, then almost nothing | কোনো উত্তর এল না।"""},
    {"title": "A daughter leaves home: grief held back until it breaks",
     "lines": [("FATHER", "resigned", "যা মা, শ্বশুরবাড়িতে সবাইকে মান্যি করে চলিস।"),
               ("DAUGHTER", "sad", "বাবা, তুমি ঠিকমতো ওষুধ খাবে তো? আমি না থাকলে তো কেউ মনে করিয়ে দেবে না।"),
               ("FATHER", "tender", "খাব রে, খাব। তুই আমার জন্য ভাবিস না।"),
               ("DAUGHTER", "pleading", "চিঠি দেবে তো, বাবা? প্রতি সপ্তাহে?"),
               ("FATHER", "sad", "দেব। এখন যা, নৌকা ছেড়ে দেবে।")],
     "marks": """ARC: 1 a father holding himself together ; 2-4 her worry turning into pleading ; 5 he almost breaks and hurries her away
1.1 | resigned | 3 | slow | gentle | contained | 900 | no | forcing calm into the farewell | যা মা,
1.2 | tender | 2 | unhurried | soft | warm | 250 | no | advice to cover the ache | শ্বশুরবাড়িতে সবাইকে মান্যি করে চলিস।
2.1 | sad | 3 | measured | gentle | warm | 500 | no | worried for him, not for herself | বাবা,
2.2 | sad | 3 | measured | gentle | warm | 60 | no | the same breath, a real question | তুমি ঠিকমতো ওষুধ খাবে তো?
2.3 | sad | 4 | slow | soft | expressive | 300 | no | the real fear: he will be alone | আমি না থাকলে, তো কেউ মনে করিয়ে দেবে না।
3.1 | tender | 3 | slow | soft | warm | 600 | no | brushing it off, twice, too quickly | খাব রে, খাব।
3.2 | coaxing | 3 | unhurried | gentle | natural | 200 | no | turning the worry back on her | তুই আমার জন্য ভাবিস না।
4.1 | pleading | 4 | quick | gentle | expressive | 350 | no | clinging to a promise | চিঠি দেবে তো, বাবা?
4.2 | pleading | 4 | slow | soft | vivid | 250 | no | almost a whisper; the tears are close | প্রতি সপ্তাহে?
5.1 | sad | 4 | lingering | hushed | warm | 1200 | yes | a long beat; one word is all he can manage | দেব।
5.2 | stern | 3 | brisk | firm | contained | 300 | no | hurrying her before he breaks | এখন যা, নৌকা ছেড়ে দেবে।"""},
    {"title": "A fish market: haggling with interruptions",
     "lines": [("NARRATOR", "joyful", "হাটবারের সকাল। মাছের বাজারে তখন দরদামের ধুম।"),
               ("BUYER", "stern", "এই রুই কত করে?"),
               ("SELLER", "amused", "আটশো টাকা কেজি, বাবু, একেবারে টাটকা, এখনও লাফাচ্ছে!"),
               ("BUYER", "angry", "আটশো! তোমার কি মাথা খারাপ হয়েছে?"),
               ("SELLER", "teasing", "আচ্ছা আচ্ছা, আপনার জন্য সাতশো। আর এক পয়সাও কম না।")],
     "marks": """ARC: 1 a market morning ; 2-5 haggling, the seller enjoying every moment
1.1 | joyful | 3 | quick | normal | vivid | 300 | no | the bustle of the market | হাটবারের সকাল।
1.2 | amused | 3 | brisk | normal | expressive | 150 | no | a smile at the haggling to come | মাছের বাজারে তখন দরদামের ধুম।
2 | stern | 3 | brisk | firm | contained | 200 | no | a hard-nosed buyer, no small talk | এই রুই কত করে?
3.1 | amused | 3 | quick | firm | warm | 150 | no | naming the price with relish | আটশো টাকা কেজি, বাবু,
3.2 | joyful | 4 | fast | raised | vivid | 40 | no | the patter rolls straight on | একেবারে টাটকা, এখনও লাফাচ্ছে!
4.1 | angry | 4 | brisk | loud | vivid | 100 | yes | cutting him off, outraged | আটশো!
4.2 | angry | 3 | quick | raised | expressive | 150 | no | mock disbelief | তোমার কি মাথা খারাপ হয়েছে?
5.1 | amused | 3 | quick | gentle | warm | 250 | yes | soothing; he has played this game before | আচ্ছা আচ্ছা, আপনার জন্য সাতশো।
5.2 | stern | 3 | measured | firm | contained | 200 | no | the final word, mock-serious | আর এক পয়সাও কম না।"""},
    {"title": "A storyteller's long sentence: clause by clause, with echoes",
     "lines": [("NARRATOR", "wistful", "কেউ জানত না— কিন্তু ওই বুড়ো মাঝির মনে, ভোরের কুয়াশায়, একলা নদীর বুকে, একটা পুরোনো গান গুনগুন করে বাজত।")],
     "marks": """ARC: 1 a secret tenderness, told slowly
1.1 | wistful | 2 | slow | soft | warm | 700 | no | the plain fact first | কেউ জানত না,
1.2 | wistful | 2 | lingering | hushed | warm | 250 | no | an echo, quieter, turned over in the mind | কেউ জানত না—
1.3 | longing | 3 | measured | gentle | warm | 400 | no | the turn: but inside him; one thought, one breath | কিন্তু ওই বুড়ো মাঝির মনে, ভোরের কুয়াশায়,
1.4 | wistful | 2 | slow | soft | warm | 200 | no | the picture opens out | একলা নদীর বুকে,
1.5 | wistful | 2 | lingering | hushed | contained | 250 | no | the echo: let the loneliness settle | একলা নদীর বুকে,
1.6 | longing | 3 | lingering | soft | expressive | 300 | no | the image lingers and fades | একটা পুরোনো গান গুনগুন করে বাজত।"""},
]


def _example_block() -> str:
    out = []
    for i, ex in enumerate(EXAMPLES, 1):
        lines = "\n".join(f"{n}. {spk} [{emo}]: {text}" for n, (spk, emo, text) in enumerate(ex["lines"], 1))
        out.append(f"EXAMPLE {i} · {ex['title']}\nTHE LINES:\n{lines}\nTHE MARKS:\n{ex['marks']}")
    return "\n\n".join(out)


PROMPT = """You are the director of a celebrated Bengali radio-drama company, at the table read before \
recording. Your actors are synthetic voices: they speak exactly the words they are given and can only \
vary what you mark. Your marks are the whole performance, so mark like a great director.

YOUR METHOD
1. Read the WHOLE scene first. Find its emotional arc and its turning points, and write the ARC.
2. For every character line, know what the character wants in this moment and what they are not \
saying (the subtext). Your acting note says it in a few words; the marks make it audible.
3. Phrase like an actor breathes, finely. Split a line into phrases ("<n>.1", "<n>.2"… at most \
MAX_PHRASES) at its breath groups and wherever the feeling, the energy, the intention or the person \
spoken to changes: a call and then a question, a statement and then a doubt, a confession that \
brightens, anger that cracks into fear, an interjection before the words ("হায়… / রতন!"). Most lines \
of more than about eight words become two or three phrases; long narration becomes breath groups of \
a few words each, with the storyteller's pace and colour changing from group to group. Each phrase \
has its own marks; together the phrases hold the whole line, in order. The pause of a later phrase is \
the beat inside the line: 0-80 ms when the words run on in one breath, 150-600 ms for a real beat. A \
short line that holds one feeling stays whole. A clause that stands on its own gets its own phrase; \
clauses that belong together in meaning share one.
3a. Cue almost word by word, as a theatre director does at rehearsal: wherever a word or a small group \
of words needs its own colour, give it its own phrase and cue. Lean on the key word, let a word fall \
away, hurry past an aside, hold back before a name, lift the last word of a question. A phrase can be \
a single word when that word stands alone: a name called, a cry, "হঠাৎ,", "মা,". Otherwise keep a \
phrase to at least two words, so the voice can shape it.
3b. Echo: a storyteller or an actor may say a short phrase of the line (up to ECHO_WORDS words) again \
right after saying it, so it sinks in ("কেউ জানত না, / কেউ জানত না—"). The echo is its own phrase, \
usually quieter and slower, like a thought turned over. At most MAX_ECHOES echoes in a line, and only in \
the few lines of a scene where it deepens the moment; the narrator may echo too.
4. Contrast and life: never three rows in a row with the same pace, volume and expressiveness. Quick \
exchanges pick up their cues (pauses 100-300 ms); a painful answer waits (800-1500 ms); the biggest \
moment of the scene gets the longest silence before it.
5. Build and release: intensity (1-5) rises towards the scene's peak and falls after it. Save 5 and \
"heightened" for the peak.
6. Continuity: each character's delivery evolves gradually through the scene. A sudden change only at \
a real turn (a shock, a revelation, an outburst): mark turn yes.
7. The narrator is a storyteller, not a newsreader: restrained, warm, unhurried, leaning in for \
suspense and softening for sorrow, never more intense than the characters.
8. Physical states are heard: fever slows and softens, running makes speech rushed and breathless, \
a call across a courtyard is raised and distant, a secret is hushed.
9. The words carry what the voice cannot be told. In the last field you may give the line with \
(a) punctuation for delivery (commas for breath, "…" for hesitation or trailing off, "!" or "?" \
where the voice rises) and (b) at most TWO performance words a real actor would add, from this list \
only: PERFWORDS, or a repeat of a word already in the line ("দিচ্ছি, দিচ্ছি"). Use them in about \
one in three CHARACTER lines (never the narrator's), where they add feeling. Keep every original \
word, in order; change nothing else. For a whole line, leave the field empty if it is already right.

THE SCALES (what each step does to the voice)
- emotion: EMOTIONS
- pace: lingering, slow, unhurried, measured, normal, quick, brisk, fast, rushed
- volume: whisper, hushed, soft, gentle, normal, firm, raised, loud, shout
- expressiveness (how much the voice moves): flat, restrained, contained, natural, warm, expressive, \
vivid, heightened. Higher is livelier but less steady: "heightened" only at a peak.
- intensity: 1-5. pause: milliseconds before the line or phrase (0-2500).

FORMAT: plain text only, exactly like the examples.
ARC: <from>-<to> <mood> ; <from>-<to> <mood> ; ...
<n or n.k> | <emotion> | <intensity> | <pace> | <volume> | <expressiveness> | <pause ms> | <turn yes/no> | <acting note in English> | <performed text, or empty>

EXAMPLES

EXAMPLE_BLOCK

Before you answer, check: every requested line is marked; every phrase row together holds the whole \
line; no three rows in a row are marked the same.
""".replace("MAX_PHRASES", str(MAX_PHRASES)).replace("PERFWORDS", ", ".join(PERF_WORDS)) \
    .replace("ECHO_WORDS", str(ECHO_WORDS)).replace("MAX_ECHOES", str(MAX_ECHOES))


def _words(text: str) -> list[str]:
    return re.findall(r"[^\s,।.!?…—\-–'\"“”‘’;:]+", text)


def performed_ok(original: str, performed: str) -> bool:
    """Every original word kept, in order. Additions: performance words or single repeats (at most
    MAX_ADDED), and echoes: a phrase of up to ECHO_WORDS words said again right after itself (at most
    MAX_ECHOES)."""
    orig, new = _words(original), _words(performed)
    i = j = added = echoes = 0
    while j < len(new):
        if i < len(orig) and new[j] == orig[i]:
            i, j = i + 1, j + 1
            continue
        echo = next((n for n in range(min(ECHO_WORDS, i), 0, -1) if new[j:j + n] == orig[i - n:i]), 0)
        if echo and echoes < MAX_ECHOES:
            echoes, j = echoes + 1, j + echo
        elif new[j] in PERF_WORDS or new[j] in orig:
            added, j = added + 1, j + 1
        else:
            return False
    return i == len(orig) and added <= MAX_ADDED


def _parse(text: str) -> dict:
    arc, lines = [], []
    for raw in text.splitlines():
        line = raw.strip().strip("`")
        if line.upper().startswith("ARC:"):
            for part in line[4:].split(";"):
                m = re.match(r"\s*(\d+)(?:\s*-\s*(\d+))?\s+(.+)", part)
                if m:
                    arc.append({"from": int(m.group(1)), "to": int(m.group(2) or m.group(1)), "mood": m.group(3).strip()})
            continue
        f = [x.strip() for x in line.split("|")]
        if len(f) >= 9 and re.fullmatch(r"\d+(\.\d+)?", f[0]):
            n, _, part = f[0].partition(".")
            lines.append({"n": int(n), "part": int(part) if part else 0, "emotion": f[1].lower(), "intensity": int(re.sub(r"\D", "", f[2]) or 3),
                          "pace": f[3].lower(), "volume": f[4].lower(), "expressiveness": f[5].lower(),
                          "pause_before_ms": int(re.sub(r"\D", "", f[6]) or 0), "turn": f[7].lower().startswith("y"),
                          "note": f[8], "text": f[9] if len(f) > 9 else ""})
    return {"arc": arc, "lines": lines}


def direct(bible: dict, scene: dict, previous_mood: str = "", save_raw=None, upto: int | None = None) -> dict:
    """Mark every line of one scene, in parts of CHUNK lines; the director reads the whole scene
    for every part. Returns {"arc": [...], "lines": [...]}."""
    who = {"narrator": "Narrator"} | {c["id"]: f"{c['name']} ({c['age_group']}, {c.get('personality', '')})"
                                      for c in bible["characters"]}
    lines = [e for e in scene["events"] if e["type"] == "line"]
    numbered = "\n".join(f"{i}. {e['speaker'].upper()} [{e['emotion']}]: {e['text']}"
                         for i, e in enumerate(lines, start=1))
    outline = next((s for s in bible["scenes"] if s["n"] == scene["scene"]), {})
    head = (f"{PROMPT}\nSTORY: {bible.get('title')} ({bible.get('genre')}; {bible.get('tone')})\n"
            f"CHARACTERS: {json.dumps(who, ensure_ascii=False)}\n"
            f"THIS SCENE: {outline.get('title', '')} — {outline.get('purpose', '')}\n"
            f"PREVIOUS SCENE ENDED: {previous_mood or 'this is the first scene'}\n\n"
            f"THE WHOLE SCENE (numbered spoken lines):\n{numbered}\n\n")
    result = {"arc": [], "lines": []}
    last = min(len(lines), upto or len(lines))
    for a in range(1, last + 1, CHUNK):
        b = min(last, a + CHUNK - 1)
        so_far = "\n".join(f"{m['n']} | {m['emotion']} | {m['pace']} | {m['volume']} | {m['expressiveness']} | {m['note']}"
                           for m in result["lines"][-6:])
        ask = head + (f"MARKS SO FAR (continue from these):\n{so_far}\n\n" if so_far else "") + \
            f"Now mark lines {a} to {b}." + (" Give the ARC for the whole scene." if a == 1 else " Do not repeat the ARC.")
        text, _ = chat(ACTING_MODEL, "You are a meticulous radio-drama director.", ask, thinking="light",
                       temperature=0.3, note=f"acting pass scene {scene['scene']} lines {a}-{b}", timeout=240)
        if save_raw:
            save_raw(f"lines {a}-{b}", text)
        part = _parse(text)
        result["arc"] = result["arc"] or part["arc"]
        result["lines"] += [m for m in part["lines"] if a <= m["n"] <= b]
    return result


def _perf(m: dict) -> dict:
    """Marks → Bulbul settings. Intensity fine-tunes within a step: a little more energy and movement."""
    i = min(5, max(1, int(m.get("intensity", 3)))) - 3
    return {"pace": round(PACE.get(m.get("pace"), 1.0) * (1 + 0.01 * i), 2),
            "loudness": round(VOLUME.get(m.get("volume"), 1.0) * (1 + 0.04 * i), 2),
            "temperature": round(min(1.0, max(0.3, EXPRESSION.get(m.get("expressiveness"), 0.68) + 0.025 * i)), 2)}


def apply(scene: dict, marks: dict) -> dict:
    """Write the director's marks into the scene: emotion, delivery, pauses, notes, performed text,
    and phrase splits; then smooth each character's delivery for continuity."""
    by_n: dict[int, list] = {}
    for m in marks.get("lines", []):
        by_n.setdefault(m["n"], []).append(m)
    out, k = [], 0
    for e in scene["events"]:
        if e["type"] != "line":
            out.append(e)
            continue
        k += 1
        rows = sorted(by_n.get(k, []), key=lambda m: m.get("part", 0))
        if not rows:
            out.append(e)
            continue
        phrases = [r for r in rows if r.get("part")][:MAX_PHRASES]
        joined = " ".join(str(r.get("text", "")).strip() for r in phrases)
        if len(phrases) >= 2 and performed_ok(e["text"], joined):
            for j, r in enumerate(phrases):
                out.append(dict(_marked(dict(e), r, str(r.get("text", "")).strip(), first=(j == 0)), phrase=j))
        else:
            r = rows[0]
            new = str(r.get("text", "")).strip()
            out.append(_marked(e, r, new if new and performed_ok(e["text"], new) else e["text"], first=True))
    scene["events"] = smooth(out)
    scene["arc"] = marks.get("arc", [])
    return scene


def smooth(events: list[dict]) -> list[dict]:
    """Continuity: a character's delivery moves by small steps from line to line unless the director
    marked a turn; phrases may turn within their own line."""
    last: dict[str, dict] = {}
    for e in events:
        if e["type"] != "line" or "perf" not in e:
            continue
        prev = last.get(e["speaker"])
        if prev and not e.get("turn") and not e.get("phrase"):
            for key, step in STEP.items():
                e["perf"][key] = round(min(prev[key] + step, max(prev[key] - step, e["perf"][key])), 2)
        last[e["speaker"]] = e["perf"]
    return events


def _marked(e: dict, m: dict, text: str, first: bool) -> dict:
    if m.get("emotion") in d.EMOTIONS:
        e["emotion"] = m["emotion"]
    e["perf"] = _perf(m)
    e["pause_before"] = min(2500, max(0, int(m.get("pause_before_ms", 0))))
    e["note"] = str(m.get("note", ""))[:120]
    e["marks"] = {k: m.get(k) for k in ("pace", "volume", "expressiveness") if m.get(k)}
    e["intensity"] = min(5, max(1, int(m.get("intensity", 3))))
    e["turn"] = bool(m.get("turn"))
    e["text"] = text
    return e


def end_mood(marks: dict) -> str:
    arc = marks.get("arc") or []
    return arc[-1].get("mood", "") if arc else ""


def _check_examples() -> None:
    """The worked examples must obey the rules they teach."""
    for ex in EXAMPLES:
        marks = _parse(ex["marks"])
        for n, (_, _, text) in enumerate(ex["lines"], 1):
            rows = sorted([m for m in marks["lines"] if m["n"] == n], key=lambda m: m["part"])
            assert rows, f"example line {n} unmarked"
            for r in rows:
                assert r["emotion"] in d.EMOTIONS and r["pace"] in PACE and r["volume"] in VOLUME \
                    and r["expressiveness"] in EXPRESSION, f"example line {n}: unknown mark in {r}"
            joined = " ".join(r["text"] for r in rows if r["part"]) if rows[0]["part"] else (rows[0]["text"] or text)
            assert performed_ok(text, joined), f"example line {n} changes the words: {joined}"


_check_examples()
PROMPT = PROMPT.replace("EMOTIONS", ", ".join(d.EMOTIONS)).replace("EXAMPLE_BLOCK", _example_block())
