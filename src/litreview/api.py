"""Public API — the single ``review()`` entry point."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from litreview.config import DEFAULT_REQUEST_DELAYS, Settings
from litreview.models import Paper, SearchPlan
from litreview.pipeline import run_search

# Stopwords / overly broad tokens for title filtering
_QUERY_STOPWORDS = frozenset({
    "a", "an", "the", "of", "for", "in", "on", "with", "and", "or", "to", "from", "by",
    "via", "using", "based", "about", "into", "over", "under", "between", "among",
})
_GENERIC_SHORT = frozenset({"ai", "ml", "llm", "nlp", "cv", "ir", "iot"})


def _terms_from_keyword(keyword: str) -> tuple[List[str], List[str]]:
    """Derive title + relevance terms from a free-text query (not empty lists)."""
    raw = re.sub(r"[^\w\s-]", " ", keyword.lower())
    tokens = [t for t in raw.split() if t and t not in _QUERY_STOPWORDS]
    if not tokens:
        tokens = [keyword.strip().lower()]

    title_terms: List[str] = []
    for t in tokens:
        if len(t) >= 4:
            title_terms.append(t)
        elif t not in _GENERIC_SHORT and len(t) >= 3:
            title_terms.append(t)
    if not title_terms:
        title_terms = [t for t in tokens if t not in _GENERIC_SHORT]
    if not title_terms:
        title_terms = tokens[:2]

    relevance_terms: List[str] = []
    phrase = " ".join(tokens)
    if phrase:
        relevance_terms.append(phrase)
    for t in tokens:
        if t not in relevance_terms:
            relevance_terms.append(t)
        if "-" not in t and len(t) > 4:
            hyphen = re.sub(r"([a-z])(task|agent|model)", r"\1-\2", t)
            if hyphen != t and hyphen not in relevance_terms:
                relevance_terms.append(hyphen)

    return title_terms, relevance_terms


def review(
    keyword: str,
    *,
    year_start: int = 2020,
    year_end: int = 2026,
    max_per_query: int = 100,
    output_dir: Optional[str] = None,
    sources: Optional[List[str]] = None,
    semantic_scholar_api_key: Optional[str] = None,
    core_api_key: Optional[str] = None,
    excel: bool = False,
    debug: bool = True,
    required_title_terms: Optional[List[str]] = None,
    relevance_terms: Optional[List[str]] = None,
) -> Tuple[List[Paper], Dict]:
    """Run a full multi-source literature review for *keyword*.

    Parameters
    ----------
    keyword:
        Topic to search, e.g. ``"machine learning fairness"``.
    year_start:
        Earliest publication year to include (default ``2020``).
    year_end:
        Latest publication year to include (default ``2026``).
    max_per_query:
        Maximum results fetched from each source per query (default ``100``).
    output_dir:
        Folder for output files. Defaults to current directory.
        Saves ``.json`` by default; add ``excel=True`` for ``.xlsx`` too.
    sources:
        Restrict to specific source keys, e.g.
        ``["semantic_scholar", "arxiv", "openalex"]``.
        ``None`` uses nine sources that need no API key.
        Include ``semantic_scholar`` or ``core`` only if you provide keys
        (env var, ``semantic_scholar_api_key`` / ``core_api_key``, or prompt).
    semantic_scholar_api_key:
        Optional Semantic Scholar key (skips prompt when set).
    core_api_key:
        Optional CORE key (skips prompt when set).
    excel:
        Also save a styled ``.xlsx`` spreadsheet (default ``False``).
    debug:
        Print per-source progress lines (default ``True``).
    required_title_terms:
        Title must contain at least one of these (default: derived from *keyword*).
    relevance_terms:
        Title/abstract must match most of these (default: derived from *keyword*).

    Returns
    -------
    tuple[list[Paper], dict]
        ``(papers, stats)`` where *papers* is deduplicated and filtered, and
        *stats* holds raw counts per source plus summary totals.

    Examples
    --------
    Basic search — all sources, last six years:

    >>> from litreview import review
    >>> papers, stats = review("retrieval augmented generation")

    Restrict to specific sources and years:

    >>> papers, stats = review(
    ...     "transformer attention mechanism",
    ...     year_start=2022,
    ...     sources=["semantic_scholar", "arxiv"],
    ... )

    Save results to a custom folder:

    >>> papers, stats = review("CRISPR gene editing", output_dir="results/")
    """
    if not keyword or not keyword.strip():
        raise ValueError("keyword must be a non-empty string")

    kw = keyword.strip()
    auto_title, auto_relevance = _terms_from_keyword(kw)
    title_terms = required_title_terms if required_title_terms is not None else auto_title
    rel_terms = relevance_terms if relevance_terms is not None else auto_relevance

    settings = Settings(
        output_basename=_safe_filename(kw),
        year_start=year_start,
        year_end=year_end,
        max_per_query=max_per_query,
        debug=debug,
        required_title_terms=title_terms,
        relevance_rag_terms=rel_terms,
        enabled_sources=sources,
        semantic_scholar_api_key=semantic_scholar_api_key,
        core_api_key=core_api_key,
        export_excel=excel,
        request_delays=dict(DEFAULT_REQUEST_DELAYS),
        search_plans=[{"category": kw, "default_query": kw}],
    )

    out = Path(output_dir).resolve() if output_dir else Path.cwd()
    out.mkdir(parents=True, exist_ok=True)

    return run_search(settings=settings, output_dir=out)


def _safe_filename(text: str, max_len: int = 60) -> str:
    """Convert arbitrary text to a safe filename stem."""
    safe = re.sub(r"[^\w\s-]", "", text.lower())
    safe = re.sub(r"\s+", "_", safe.strip())
    return safe[:max_len]
