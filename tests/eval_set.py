"""Labelled retrieval evaluation set: (query, expected source file).

Covers English, Roman Urdu, city-specific and paraphrased questions.
Used by tests/test_retrieval.py and scripts/eval_retrieval.py.
"""
EVAL_SET = [
    ("Garbage hasn't been collected in my street for a week", "garbage.txt"),
    ("who picks up trash in Lahore", "garbage.txt"),
    ("people dumping waste in empty plot near my house", "garbage.txt"),
    ("kachra nahi uthaya gaya kai din se", "garbage.txt"),
    ("water pipe burst in my street", "water.txt"),
    ("WASA Lahore helpline number", "water.txt"),
    ("dirty contaminated water coming from tap", "water.txt"),
    ("sewer line overflowing in Karachi", "water.txt"),
    ("electricity has been out since morning", "electricity.txt"),
    ("my electricity bill is too high, overbilling", "electricity.txt"),
    ("how to apply for a new electricity connection", "electricity.txt"),
    ("LESCO complaint number", "electricity.txt"),
    ("bijli kab aayegi load shedding bohat hai", "electricity.txt"),
    ("house on fire what do I do", "emergency.txt"),
    ("road accident near my house", "emergency.txt"),
    ("ambulance number in Karachi", "emergency.txt"),
    ("flood in our area where to go", "emergency.txt"),
    ("my phone was snatched how do I file an FIR", "crime.txt"),
    ("police are refusing to register my FIR", "crime.txt"),
    ("someone is blackmailing me online", "crime.txt"),
    ("women harassment helpline punjab", "crime.txt"),
    ("I can smell gas in my kitchen", "gas_roads.txt"),
    ("sui gas pressure is very low", "gas_roads.txt"),
    ("is it safe to sleep with gas heater on", "gas_roads.txt"),
    ("big pothole on main road who fixes it", "gas_roads.txt"),
    ("streetlights not working in our sector", "gas_roads.txt"),
    ("open manhole on the road is dangerous", "gas_roads.txt"),
]
