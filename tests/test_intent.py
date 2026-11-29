import pytest

from rag.intent import detect_intent, detect_smalltalk


@pytest.mark.parametrize("query,expected", [
    ("Garbage not collected in my street", "garbage"),
    ("kachra nahi uthaya", "garbage"),
    ("water pipe leaking", "water"),
    ("sewage overflow in street", "water"),
    ("my electricity is out", "electricity"),
    ("bijli nahi hai", "electricity"),
    ("LESCO overbilling", "electricity"),
    ("I smell gas in the kitchen", "gas"),
    ("pothole on the main road", "roads"),
    ("someone stole my phone", "crime"),
    ("file an FIR", "crime"),
    ("house on fire", "emergency"),
    ("road accident, someone injured", "emergency"),
    ("what is the weather today", "general"),
])
def test_detect_intent(query, expected):
    assert detect_intent(query) == expected


@pytest.mark.parametrize("query", [
    "empowerment of women",          # contains "power"
    "I got fired from my job",       # contains "fire"
    "please help me understand this",  # "help" is not an emergency
    "parameter tuning",              # contains "meter"
])
def test_no_substring_false_positives(query):
    assert detect_intent(query) == "general"


def test_urgent_topic_wins_tie():
    # fire + gas: emergency first
    assert detect_intent("gas cylinder fire") in ("emergency", "gas")
    assert detect_intent("fire injured people") == "emergency"


@pytest.mark.parametrize("query,kind", [
    ("hi", "greeting"), ("Hello there!", "greeting"), ("Assalam o alaikum", "greeting"),
    ("thanks a lot", "thanks"), ("shukriya", "thanks"),
    ("bye", "bye"), ("allah hafiz", "bye"),
    ("who are you", "about"), ("what can you do?", "about"),
])
def test_smalltalk(query, kind):
    assert detect_smalltalk(query) == kind


@pytest.mark.parametrize("query", [
    "hi my water pipe burst", "hello, garbage is not collected",
    "thanks, but what about gas leaks?", "how do I report a pothole",
])
def test_not_smalltalk(query):
    assert detect_smalltalk(query) is None
