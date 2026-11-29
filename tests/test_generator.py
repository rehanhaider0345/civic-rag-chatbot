from types import SimpleNamespace

import rag.generator as gen
from rag.retriever import Doc


def test_messages_include_context_history_and_task():
    docs = [Doc("Call WASA 042-111-09-27-22", {"source": "water.txt"})]
    history = [{"role": "user", "content": "earlier"}, {"role": "assistant", "content": "reply"}]
    msgs = gen.build_messages("now", docs, "water hint", history, task_prompt="WRITE LETTER")
    assert msgs[0]["role"] == "system"
    assert "042-111-09-27-22" in msgs[0]["content"]
    assert "WRITE LETTER" in msgs[0]["content"] and "water hint" in msgs[0]["content"]
    assert msgs[1:3] == history and msgs[-1] == {"role": "user", "content": "now"}


def test_prompt_forbids_invented_numbers():
    assert "Never invent" in gen.BASE_PROMPT


def test_source_titles_are_readable_and_unique():
    docs = [Doc("a", {"source": "water.txt"}), Doc("b", {"source": "water.txt"}),
            Doc("c", {"source": "/x/crime.txt"})]
    assert gen.source_titles(docs) == ["Water & Drainage Guide", "Crime & Police Guide"]


def _fake_client(content=None, exc=None, models=("openai/gpt-oss-120b",)):
    def create(**kwargs):
        if exc:
            raise exc
        _fake_client.kwargs = kwargs
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])
    return SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create)),
        models=SimpleNamespace(list=lambda: SimpleNamespace(data=[SimpleNamespace(id=m) for m in models])),
    )


def test_generate_ok(monkeypatch):
    monkeypatch.setattr(gen, "get_client", lambda: _fake_client("answer"))
    monkeypatch.setattr(gen, "get_model", lambda: "openai/gpt-oss-120b")
    r = gen.generate_answer("q", [], "hint")
    assert r == {"answer": "answer", "ok": True, "grounded": True}
    assert _fake_client.kwargs["reasoning_effort"] == "low"


def test_generate_empty_or_error_is_graceful(monkeypatch):
    monkeypatch.setattr(gen, "get_model", lambda: "llama-3.1-8b-instant")
    monkeypatch.setattr(gen, "get_backup_model", lambda: None)
    for client in (_fake_client(""), _fake_client(exc=RuntimeError("boom"))):
        monkeypatch.setattr(gen, "get_client", lambda c=client: c)
        r = gen.generate_answer("q", [], "hint")
        assert not r["ok"] and "1122" in r["answer"]


def _clear():
    for f in (gen.available_models, gen.get_model, gen.get_backup_model):
        f.cache_clear()


def test_model_fallback_when_default_retired(monkeypatch):
    _clear()
    monkeypatch.setattr(gen, "MODEL_NAME", "retired-model")
    monkeypatch.setattr(gen, "get_client", lambda: _fake_client(models=("whisper-large-v3", "llama-3.1-8b-instant")))
    assert gen.get_model() == "llama-3.1-8b-instant"
    _clear()


def test_backup_model_used_when_primary_rate_limited(monkeypatch):
    used = []

    def create(**kw):
        used.append(kw["model"])
        if kw["model"] == "openai/gpt-oss-120b":
            raise RuntimeError("429 rate limit")
        assert "reasoning_effort" not in kw
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="ok from backup"))])

    client = _fake_client(models=("openai/gpt-oss-120b", "openai/gpt-oss-20b"))
    client.chat.completions.create = create
    monkeypatch.setattr(gen, "get_client", lambda: client)
    monkeypatch.setattr(gen, "get_model", lambda: "openai/gpt-oss-120b")
    monkeypatch.setattr(gen, "get_backup_model", lambda: "openai/gpt-oss-20b")
    r = gen.generate_answer("q", [], "hint")
    assert r["ok"] and r["answer"] == "ok from backup"
    assert used == ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]


CTX = "SNGPL and SSGC helpline 1199. LESCO: 042-111-000-123. K-Electric 118. Police 15. Section 154 CrPC."


def test_grounded_numbers_pass():
    ans = "Call **1199** or LESCO 042\u2011111\u2011000\u2011123 (non-breaking dashes). K-Electric **118**."
    assert gen.ungrounded_numbers(ans, CTX) == []


def test_invented_numbers_are_flagged():
    ans = "Call SNGPL 1900 or SSGC 1915 right away."
    assert gen.ungrounded_numbers(ans, CTX) == ["1900", "1915"]


def test_durations_years_and_sections_are_not_numbers():
    ans = "Wait 48 hours, then 15-30 working days. Since 2016 under Section 154. Costs Rs 500."
    assert gen.ungrounded_numbers(ans, CTX) == []


def test_numbers_from_the_user_are_allowed():
    assert gen.ungrounded_numbers("Your complaint 778899 is noted", CTX, query="complaint no 778899") == []


def test_retry_fixes_invented_number(monkeypatch):
    replies = iter(["Call SNGPL 1900 now.", "Call the gas helpline **1199** now."])
    client = _fake_client()
    client.chat.completions.create = lambda **kw: SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=next(replies)))])
    monkeypatch.setattr(gen, "get_client", lambda: client)
    monkeypatch.setattr(gen, "get_model", lambda: "llama-3.1-8b-instant")
    r = gen.generate_answer("gas leak", [Doc(CTX, {"source": "gas_roads.txt"})], "hint")
    assert r["ok"] and r["grounded"] and "1199" in r["answer"] and "1900" not in r["answer"]


def test_persistent_invented_number_gets_warning(monkeypatch):
    monkeypatch.setattr(gen, "get_client", lambda: _fake_client("Call 9876 now."))
    monkeypatch.setattr(gen, "get_model", lambda: "llama-3.1-8b-instant")
    r = gen.generate_answer("q", [Doc(CTX, {})], "hint")
    assert r["ok"] and not r["grounded"] and "couldn't verify" in r["answer"]
