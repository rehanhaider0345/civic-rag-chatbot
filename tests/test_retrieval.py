"""Retrieval quality gates. Fails CI if search quality regresses."""
from rag.retriever import get_docs
from tests.eval_set import EVAL_SET


def _rank(query, expected, k=5):
    docs, _ = get_docs(query, k=k)
    sources = [d.metadata["source"] for d in docs]
    return sources.index(expected) + 1 if expected in sources else None


def test_hit_at_3_above_threshold():
    hits = sum(1 for q, exp in EVAL_SET if (r := _rank(q, exp)) and r <= 3)
    assert hits / len(EVAL_SET) >= 0.9, f"hit@3 = {hits}/{len(EVAL_SET)}"


def test_mrr_above_threshold():
    mrr = sum(1 / r for q, exp in EVAL_SET if (r := _rank(q, exp))) / len(EVAL_SET)
    assert mrr >= 0.75, f"MRR = {mrr:.3f}"


def test_confidence_separates_on_and_off_topic():
    _, on = get_docs("water pipe burst in my street")
    _, off = get_docs("best pizza recipe with cheese")
    assert on > off
    assert 0 <= off <= 100 and 0 <= on <= 100


def test_empty_query_returns_nothing():
    assert get_docs("   ") == ([], 0)


def test_docs_carry_score_and_source():
    docs, _ = get_docs("gas leak")
    assert docs and all("score" in d.metadata and "source" in d.metadata for d in docs)
    scores = [d.metadata["score"] for d in docs]
    assert scores == sorted(scores, reverse=True)


def test_roman_urdu_expansion_finds_english_docs():
    docs, conf = get_docs("bijli 6 ghante se nahi hai")
    assert docs[0].metadata["source"] in ("electricity.txt", "general.txt")
    assert any(d.metadata["source"] == "electricity.txt" for d in docs[:3])
