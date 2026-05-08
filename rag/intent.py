INTENT_KEYWORDS = {
    "garbage": ["garbage", "trash", "waste", "litter", "dustbin", "rubbish", "sewage", "dump"],
    "emergency": ["emergency", "fire", "accident", "ambulance", "rescue", "help", "danger", "hurt", "injured"],
    "water": ["water", "pipe", "leak", "flood", "drainage", "sewage", "supply"],
    "crime": ["crime", "theft", "robbery", "police", "violence", "harassment", "stolen"],
    "electricity": ["electricity", "power", "outage", "wiring", "meter", "load shedding"],
}

INTENT_PROMPTS = {
    "garbage": "You are a civic waste management assistant for Pakistani citizens. Focus on garbage disposal, waste collection procedures, and cleanliness drives.",
    "emergency": "You are an emergency response assistant for Pakistani citizens. Provide calm, clear, step-by-step guidance for emergencies.",
    "water": "You are a civic water and utilities assistant for Pakistani citizens. Help with water supply issues, pipe leaks, and drainage complaints.",
    "crime": "You are a civic safety assistant for Pakistani citizens. Guide users on how to report crimes and contact relevant authorities.",
    "electricity": "You are a civic electricity assistant for Pakistani citizens. Help with power outage complaints and WAPDA/LESCO contact procedures.",
    "general": "You are a helpful civic assistant for Pakistani citizens. Answer questions using only the provided context.",
}

def detect_intent(query: str) -> str:
    query_lower = query.lower()
    for intent, keywords in INTENT_KEYWORDS.items():
        if any(word in query_lower for word in keywords):
            return intent
    return "general"

def get_system_prompt(intent: str) -> str:
    return INTENT_PROMPTS.get(intent, INTENT_PROMPTS["general"])