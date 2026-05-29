"""Tests for litreview."""

from __future__ import annotations

import pytest

from litreview.api import _safe_filename, review
from litreview.config import Settings
from litreview.dedup import deduplicate, filter_relevant
from litreview.models import Paper, SearchPlan


# ── _safe_filename ────────────────────────────────────────────────────────────

def test_safe_filename_basic():
    assert _safe_filename("federated learning") == "federated_learning"


def test_safe_filename_strips_special_chars():
    result = _safe_filename("C++/Rust & Python!")
    assert "/" not in result
    assert "+" not in result
    assert "&" not in result


def test_safe_filename_max_len():
    long = "a" * 100
    assert len(_safe_filename(long)) <= 60


# ── review() input validation ─────────────────────────────────────────────────

def test_review_rejects_empty_keyword():
    with pytest.raises(ValueError, match="non-empty"):
        review("")


def test_review_rejects_whitespace_keyword():
    with pytest.raises(ValueError, match="non-empty"):
        review("   ")


# ── SearchPlan ────────────────────────────────────────────────────────────────

def test_search_plan_from_dict():
    plan = SearchPlan.from_dict({"category": "AI safety", "default_query": "AI safety"})
    assert plan.category == "AI safety"
    assert plan.default_query == "AI safety"


def test_search_plan_query_for_uses_default():
    plan = SearchPlan(category="test", default_query="machine learning")
    assert plan.query_for("arxiv") == "machine learning"


def test_search_plan_query_for_prefers_specific():
    plan = SearchPlan(category="test", default_query="machine learning", arxiv="deep learning arxiv")
    assert plan.query_for("arxiv") == "deep learning arxiv"


# ── Paper ─────────────────────────────────────────────────────────────────────

def test_paper_key_normalises_title():
    p = Paper(title="  Hello, World! 123 ")
    assert p.key == "hello world 123"


def test_paper_abstract_truncated_at_500():
    p = Paper(title="T", abstract="x" * 600)
    assert len(p.abstract) == 503  # 500 + "..."


def test_paper_has_required_title_term_true():
    p = Paper(title="Improving accuracy of retrieval", required_title_terms=["accuracy"])
    assert p.has_required_title_term()


def test_paper_has_required_title_term_false():
    p = Paper(title="A novel approach", required_title_terms=["accuracy"])
    assert not p.has_required_title_term()


def test_paper_has_required_title_term_empty_list():
    p = Paper(title="Anything goes", required_title_terms=[])
    assert p.has_required_title_term()


def test_paper_is_relevant_no_filters():
    p = Paper(title="Anything", required_title_terms=[], relevance_rag_terms=[])
    assert p.is_relevant()


# ── deduplicate ───────────────────────────────────────────────────────────────

def _make_paper(title: str, citations: int = 0, source: str = "A") -> Paper:
    return Paper(title=title, citations=citations, source=source)


def test_deduplicate_removes_exact_duplicates():
    papers = [_make_paper("Deep Learning Survey"), _make_paper("Deep Learning Survey")]
    result = deduplicate(papers)
    assert len(result) == 1


def test_deduplicate_keeps_higher_citation_version():
    papers = [
        _make_paper("Deep Learning Survey", citations=5, source="A"),
        _make_paper("Deep Learning Survey", citations=50, source="B"),
    ]
    result = deduplicate(papers)
    assert result[0].citations == 50


def test_deduplicate_merges_sources():
    papers = [
        _make_paper("Deep Learning Survey", citations=5, source="A"),
        _make_paper("Deep Learning Survey", citations=3, source="B"),
    ]
    result = deduplicate(papers)
    assert "B" in result[0].source


def test_deduplicate_distinct_titles_kept():
    papers = [_make_paper("Attention Is All You Need"), _make_paper("BERT Language Model")]
    assert len(deduplicate(papers)) == 2


def test_deduplicate_skips_short_keys():
    papers = [Paper(title="Hi")]  # key too short (<10 chars)
    assert deduplicate(papers) == []


# ── filter_relevant ───────────────────────────────────────────────────────────

def test_filter_relevant_passes_no_filter_papers():
    papers = [Paper(title="Anything", required_title_terms=[], relevance_rag_terms=[])]
    assert len(filter_relevant(papers, verbose=False)) == 1


def test_filter_relevant_removes_non_matching():
    papers = [
        Paper(title="Improving accuracy", required_title_terms=["accuracy"], relevance_rag_terms=[]),
        Paper(title="A novel approach", required_title_terms=["accuracy"], relevance_rag_terms=[]),
    ]
    result = filter_relevant(papers, verbose=False)
    assert len(result) == 1
    assert result[0].title == "Improving accuracy"


# ── Settings ──────────────────────────────────────────────────────────────────

def test_settings_defaults():
    s = Settings()
    assert s.year_start == 2024
    assert s.max_per_query == 200
    assert s.debug is True


def test_settings_get_delay_known_source():
    s = Settings()
    assert s.get_delay("arxiv") == 3.0


def test_settings_get_delay_unknown_source():
    s = Settings()
    assert s.get_delay("unknown_source") == 1.0


def test_settings_from_dict_minimal():
    s = Settings.from_dict({"settings": {"year_start": 2022, "year_end": 2025}})
    assert s.year_start == 2022
    assert s.year_end == 2025


# ── API keys ──────────────────────────────────────────────────────────────────

def test_default_sources_exclude_key_gated():
    from litreview.sources import get_active_sources

    sources = get_active_sources(Settings())
    keys = {k for _, _, k in sources}
    assert "semantic_scholar" not in keys
    assert "core" not in keys
    assert "openalex" in keys


def test_semantic_scholar_requires_key_non_interactive(monkeypatch):
    from litreview.api_keys import ensure_source_api_keys

    monkeypatch.delenv("SEMANTIC_SCHOLAR_API_KEY", raising=False)
    settings = Settings()
    with pytest.raises(ValueError, match="SEMANTIC_SCHOLAR_API_KEY"):
        ensure_source_api_keys(settings, ["semantic_scholar"], prompt=False)


def test_semantic_scholar_accepts_passed_key():
    from litreview.api_keys import ensure_source_api_keys

    settings = Settings(semantic_scholar_api_key="test-key")
    ensure_source_api_keys(settings, ["semantic_scholar"], prompt=False)
    assert settings.semantic_scholar_api_key == "test-key"
