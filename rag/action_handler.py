ACTION_KEYWORDS = [
    "write", "draft", "compose", "application", "email",
    "letter", "format", "template", "complaint letter", "apply"
]

def is_action_request(query: str) -> bool:
    q = query.lower()
    return any(word in q for word in ACTION_KEYWORDS)

def get_action_prompt(intent: str) -> str:
    authority_map = {
        "garbage": {
            "authority": "Lahore Waste Management Company / SSWMB Karachi / Local Municipal Corporation",
            "subject": "Complaint Regarding Uncollected Garbage / Waste Mismanagement",
            "department": "Solid Waste Management Department"
        },
        "water": {
            "authority": "WASA / KWSB / Local Water Board",
            "subject": "Complaint Regarding Water Supply Disruption / Drainage Issue",
            "department": "Water and Sanitation Department"
        },
        "electricity": {
            "authority": "LESCO / K-Electric / IESCO / Relevant DISCO",
            "subject": "Complaint Regarding Power Outage / Overbilling / Electrical Hazard",
            "department": "Consumer Services Department"
        },
        "emergency": {
            "authority": "District Commissioner Office / NDMA / Provincial Rescue Authority",
            "subject": "Urgent Civic Safety Complaint",
            "department": "Emergency Management Department"
        },
    }

    info = authority_map.get(intent, {
        "authority": "Concerned Municipal Authority",
        "subject": "Civic Issue Complaint",
        "department": "Civic Services Department"
    })

    return f"""You are a professional Pakistani civic assistant. 
The user wants to write a formal complaint application or email.
Draft a complete, professional formal complaint letter in English with these sections:
1. Date (write today's date placeholder as [DATE])
2. To: The {info['authority']}
3. Subject: {info['subject']}
4. Salutation: Respected Sir/Madam
5. Body: 3 paragraphs — describe the issue, mention it is unresolved, request urgent action
6. Closing: Yours sincerely, [Your Name], [Your Address], [Your Contact Number], [Your CNIC]

Use [PLACEHOLDER] brackets for any details the user must fill in themselves.
Be formal, firm but respectful. This is for Pakistani civic complaint purposes.
Do not add any extra commentary — just write the letter."""