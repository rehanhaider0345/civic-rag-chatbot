import pytest

from rag.action_handler import get_action_prompt, is_action_request


@pytest.mark.parametrize("query", [
    "Write a complaint letter about garbage",
    "write complaint letter about power outage to LESCO",
    "Draft an email to WASA about the leak",
    "Write a complaint email for this",
    "compose an application to the SHO",
    "can you write an FIR application",
    "application likh do garbage ke liye",
    "I need a complaint letter",
])
def test_action_requests(query):
    assert is_action_request(query)


@pytest.mark.parametrize("query", [
    "how to apply for new connection",
    "what is the email of LESCO",
    "where do I submit my application",
    "what format does an FIR use",
    "my electricity bill is too high",
])
def test_not_action_requests(query):
    assert not is_action_request(query)


def test_action_prompt_targets_authority():
    assert "SHO" in get_action_prompt("crime")
    assert "WASA" in get_action_prompt("water")
    assert "[YOUR NAME]" in get_action_prompt("unknown-topic")
