"""Shared helpers for all search sources."""

from __future__ import annotations

import os
from typing import List, Optional

from litreview.config import Settings
from litreview.models import Paper, SearchPlan


def plan_query(plan: SearchPlan, source_key: str) -> str:
    """Per-source query, else default_query, else empty (skip source)."""
    val = getattr(plan, source_key, "") or ""
    if isinstance(val, str) and val.strip():
        return val.strip()
    if plan.default_query.strip():
        return plan.default_query.strip()
    return ""


def year_ok(year: Optional[int], settings: Settings) -> bool:
    if year is None:
        return True
    return settings.year_start <= year <= settings.year_end


def build_paper(
    settings: Settings,
    plan: SearchPlan,
    *,
    title: str,
    authors: str = "",
    year: Optional[int] = None,
    venue: str = "",
    abstract: str = "",
    url: str = "",
    doi: str = "",
    citations: int = 0,
    source: str = "",
) -> Paper:
    return Paper(
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        abstract=abstract,
        url=url,
        doi=doi,
        citations=citations,
        source=source,
        category=plan.category,
        required_title_terms=settings.required_title_terms,
        relevance_rag_terms=settings.relevance_rag_terms,
    )


def append_if_match(
    papers: List[Paper],
    settings: Settings,
    plan: SearchPlan,
    **kwargs,
) -> None:
    paper = build_paper(settings, plan, **kwargs)
    if not paper.title:
        return
    if not year_ok(paper.year, settings):
        return
    if paper.has_required_title_term():
        papers.append(paper)


def polite_mailto(env_var: str, default: str) -> str:
    return os.getenv(env_var, default).strip() or default
