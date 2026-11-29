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
    assert r == {"answer": "answer", "ok": True}
    assert _fake_client.kwargs["reasoning_effort"] == "low"


def test_generate_empty_or_error_is_graceful(monkeypatch):
    monkeypatch.setattr(gen, "get_model", lambda: "llama-3.1-8b-instant")
    for client in (_fake_client(""), _fake_client(exc=RuntimeError("boom"))):
        monkeypatch.setattr(gen, "get_client", lambda c=client: c)
        r = gen.generate_answer("q", [], "hint")
        assert not r["ok"] and "1122" in r["answer"]


def test_model_fallback_when_default_retired(monkeypatch):
    gen.get_model.cache_clear()
    monkeypatch.setattr(gen, "MODEL_NAME", "retired-model")
    monkeypatch.setattr(gen, "get_client", lambda: _fake_client(models=("whisper-large-v3", "llama-3.1-8b-instant")))
    assert gen.get_model() == "llama-3.1-8b-instant"
    gen.get_model.cache_clear()
