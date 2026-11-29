"""Detects requests to draft a complaint letter / application / email and
builds the drafting prompt.

Only fires on an explicit drafting request ("write a complaint letter",
"draft an email to WASA", "application likh do"), not on questions that
merely contain words like "apply" or "email" ("how do I apply for a new
connection?", "what is LESCO's email?").
"""
import re

_VERBS = r"(write|draft|compose|prepare|create|generate|make|type|give me|need|want|likh|likho|likh do|bana do|banao)"
_DOCS = r"(letter|application|complaint|email|e-mail|petition|request|draft|darkhwast|arzi)"

_PATTERNS = [
    # verb ... document  ("write a formal complaint letter", "draft an email to WASA")
    re.compile(rf"\b{_VERBS}\b(?:\s+\S+){{0,5}}?\s+\b{_DOCS}s?\b"),
    # document ... verb (Roman Urdu word order: "application likh do")
    re.compile(rf"\b{_DOCS}s?\b(?:\s+\S+){{0,3}}?\s+\b(likh|likho|likh do|bana do|banao)\b"),
    # standalone document names that are clearly a drafting request
    re.compile(r"\b(complaint letter|complaint email|complaint application|formal complaint)\b"),
]

# Questions about letters/applications rather than requests to write one
_NOT_ACTION = re.compile(
    r"^(how|where|when|what|which|who|why|is|can i|do i|should i)\b(?!.*\b(write|draft|compose)\b)"
)


def is_action_request(query: str) -> bool:
    q = re.sub(r"\s+", " ", query.lower()).strip()
    if _NOT_ACTION.search(q):
        return False
    return any(p.search(q) for p in _PATTERNS)


AUTHORITIES = {
    "garbage": ("The Managing Director, Lahore Waste Management Company (LWMC) / Sindh Solid Waste Management Board (SSWMB) / Local Municipal Corporation",
                "Complaint Regarding Uncollected Garbage / Waste Mismanagement"),
    "water": ("The Managing Director, WASA / KWSB / Local Water and Sanitation Authority",
              "Complaint Regarding Water Supply Disruption / Leakage / Drainage Issue"),
    "electricity": ("The Executive Engineer / SDO, LESCO / K-Electric / IESCO / Relevant DISCO",
                    "Complaint Regarding Power Outage / Overbilling / Electrical Hazard"),
    "gas": ("The General Manager (Customer Services), SNGPL / SSGC",
            "Complaint Regarding Gas Supply / Low Pressure / Billing"),
    "emergency": ("The Deputy Commissioner / District Emergency Officer",
                  "Urgent Complaint Regarding Public Safety Hazard"),
    "crime": ("The Station House Officer (SHO), Police Station [NAME OF POLICE STATION]",
              "Application for Registration of FIR / Complaint Regarding [INCIDENT]"),
    "roads": ("The Chief Officer / Administrator, Municipal Corporation / Development Authority",
              "Complaint Regarding Damaged Road / Potholes / Streetlights"),
}
_DEFAULT = ("The Concerned Officer, [DEPARTMENT NAME]", "Complaint Regarding [CIVIC ISSUE]")


def get_action_prompt(intent: str) -> str:
    authority, subject = AUTHORITIES.get(intent, _DEFAULT)
    return f"""The user wants a formal complaint letter, application or email they can send to a Pakistani authority.

Write it in English (or in Urdu if the user explicitly asks for Urdu) with this structure:
- Date: [DATE]
- To: {authority} (pick the single authority that fits the user's city and issue; keep the address as [OFFICE ADDRESS])
- Subject: a specific subject line based on: {subject}
- Salutation: Respected Sir/Madam,
- Body: 3 short paragraphs: (1) describe the issue with location and since when, (2) say why it is serious and any earlier complaint numbers, (3) request specific action by a reasonable deadline.
- Closing: Yours sincerely, followed by [YOUR NAME], [YOUR ADDRESS], [CONTACT NUMBER], [CNIC NUMBER]

Use the details the user gave (city, area, dates, complaint numbers). Use [SQUARE BRACKET] placeholders for anything they did not give.
If it is an email, start with "Subject:" instead of the date and address block.
Be formal, firm and respectful. Output only the letter, with no extra commentary before or after it."""
