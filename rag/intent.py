"""Intent (topic) detection.

Keyword scoring with whole-word matching, so "power" does not match
"empowerment" and "fire" does not match "fired". English and common
Roman Urdu terms are both covered. The highest-scoring topic wins; ties
go to the more urgent topic (order of INTENTS).
"""
import re

# Order matters for ties: more urgent topics first.
INTENTS = ["emergency", "crime", "gas", "electricity", "water", "garbage", "roads"]

INTENT_KEYWORDS = {
    "emergency": [
        "emergency", "fire", "fires", "burning", "accident", "ambulance", "rescue", "1122",
        "injured", "injury", "hurt", "bleeding", "unconscious", "heart attack", "earthquake",
        "flood", "floods", "flooding", "collapsed", "drowning", "hospital", "aag", "hadsa",
    ],
    "crime": [
        "crime", "theft", "thief", "stolen", "stole", "robbery", "robbed", "snatched", "snatching",
        "mugged", "police", "fir", "harassment", "harassed", "violence", "assault", "kidnap",
        "kidnapped", "blackmail", "blackmailing", "fraud", "scam", "scammed", "hacked", "cyber",
        "cybercrime", "chori", "chor", "dakaiti",
    ],
    "gas": [
        "gas", "sui gas", "sngpl", "ssgc", "gas leak", "gas leakage", "gas pressure",
        "heater", "cylinder", "lpg", "carbon monoxide",
    ],
    "electricity": [
        "electricity", "electric", "power", "outage", "power cut", "load shedding", "loadshedding",
        "wapda", "lesco", "k-electric", "iesco", "fesco", "gepco", "mepco", "pesco",
        "hesco", "qesco", "sepco", "tesco", "disco", "transformer", "wire", "wires", "wiring",
        "electricity bill", "overbilling", "meter", "bijli", "light gayi",
    ],
    "water": [
        "water", "pipe", "pipeline", "leak", "leakage", "leaking", "drain", "drainage", "drains",
        "sewer", "sewerage", "sewage", "manhole", "wasa", "kwsb", "tanker", "contaminated",
        "water supply", "pani", "nala", "gutter",
    ],
    "garbage": [
        "garbage", "trash", "waste", "litter", "littering", "dustbin", "rubbish", "dump",
        "dumping", "lwmc", "sswmb", "sanitation", "sweeper", "kachra", "kooda", "safai",
    ],
    "roads": [
        "road", "roads", "pothole", "potholes", "street light", "streetlight", "streetlights",
        "street lights", "footpath", "pavement", "speed breaker", "nha", "motorway",
        "highway", "sarak", "sadak",
    ],
}

# Only matched when they make up (almost) the whole message.
SMALLTALK = {
    "greeting": ["hi", "hello", "hey", "hiya", "salam", "salaam", "assalam o alaikum",
                 "assalamualaikum", "assalam-o-alaikum", "aoa", "good morning",
                 "good afternoon", "good evening", "yo"],
    "thanks": ["thanks", "thank you", "thank u", "thx", "shukriya", "jazakallah",
               "great thanks", "ok thanks", "okay thanks", "perfect thanks"],
    "bye": ["bye", "goodbye", "see you", "allah hafiz", "khuda hafiz"],
    "about": ["who are you", "what are you", "what can you do", "how can you help",
              "what do you do", "help", "what is this"],
}

INTENT_PROMPTS = {
    "garbage": "The question is about waste and sanitation (garbage collection, littering, dumping, sweeping).",
    "emergency": "The question may be an emergency. Start with the most important helpline number and immediate safety steps, then the rest.",
    "water": "The question is about water supply, leaks, drainage, sewerage or contamination.",
    "crime": "The question is about crime, police, FIRs, harassment or cyber crime. If anyone is in danger, start with Police 15.",
    "gas": "The question is about gas supply, gas leaks, gas billing or heater safety. For a suspected leak, safety steps come first.",
    "electricity": "The question is about electricity: outages, load shedding, billing, meters, new connections or electrical hazards.",
    "roads": "The question is about roads, potholes, streetlights, open manholes or other public infrastructure.",
    "general": "The question is a general civic question.",
}

_COMPILED = {
    intent: [re.compile(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])") for k in kws]
    for intent, kws in INTENT_KEYWORDS.items()
}


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def detect_intent(query: str) -> str:
    q = _normalise(query)
    best, best_score = "general", 0
    for intent in INTENTS:
        score = sum(1 for p in _COMPILED[intent] if p.search(q))
        if score > best_score:
            best, best_score = intent, score
    return best


def detect_smalltalk(query: str):
    """Return 'greeting' / 'thanks' / 'bye' / 'about' for pure small talk, else None."""
    q = re.sub(r"[^\w\s'-]", " ", _normalise(query))
    q = re.sub(r"\s+", " ", q).strip()
    if not q or len(q.split()) > 6:
        return None
    for kind, phrases in SMALLTALK.items():
        for p in phrases:
            if q == p or q.startswith(p + " ") and len(q) <= len(p) + 12:
                # "hi there", "thanks a lot", but not "hi my water pipe burst"
                if detect_intent(q) == "general":
                    return kind
    return None


def get_system_prompt(intent: str) -> str:
    return INTENT_PROMPTS.get(intent, INTENT_PROMPTS["general"])
