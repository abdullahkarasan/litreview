"""OpenAlex API (free, no API key required)."""

from __future__ import annotations

import os
from typing import List

import requests

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import plan_query


def _reconstruct_abstract(inverted_index: dict) -> str:
    if not inverted_index:
        return ""
    try:
        wps = sorted((pos, w) for w, positions in inverted_index.items() for pos in positions)
        return " ".join(w for _, w in wps[:100])
    except Exception:
        return ""


def search_openalex(plan: SearchPlan, settings: Settings) -> List[Paper]:
    query = plan_query(plan, "openalex")
    if not query:
        return []

    papers: List[Paper] = []
    params = {
        "search": query,
        "per_page": min(settings.max_per_query, 200),
        "sort": "cited_by_count:desc",
        "filter": (
            f"from_publication_date:{settings.year_start}-01-01,"
            f"to_publication_date:{settings.year_end}-12-31"
        ),
        "select": (
            "title,authorships,publication_year,primary_location,"
            "cited_by_count,doi,id,abstract_inverted_index"
        ),
        "mailto": os.getenv("OPENALEX_MAILTO", "litreview-tool@users.noreply.github.com"),
    }
    try:
        r = requests.get("https://api.openalex.org/works", params=params, timeout=20)
        if r.status_code != 200:
            print(f"err:{r.status_code} ", end="", flush=True)
            return papers
        for item in r.json().get("results", []):
            if not item.get("title"):
                continue
            auths = item.get("authorships", [])
            names = [a.get("author", {}).get("display_name", "") for a in auths[:3]]
            auth = f"{names[0]} et al." if len(auths) > 3 else ", ".join(n for n in names if n)
            loc = item.get("primary_location") or {}
            src = loc.get("source") or {}
            doi = (item.get("doi") or "").replace("https://doi.org/", "")
            paper = Paper(
                title=item["title"],
                authors=auth,
                year=item.get("publication_year"),
                venue=src.get("display_name", ""),
                abstract=_reconstruct_abstract(item.get("abstract_inverted_index")),
                url=item.get("id", ""),
                doi=doi,
                citations=item.get("cited_by_count", 0),
                source="OpenAlex",
                category=plan.category,
                required_title_terms=settings.required_title_terms,
                relevance_rag_terms=settings.relevance_rag_terms,
            )
            if paper.has_required_title_term():
                papers.append(paper)
    except Exception:
        print("fail ", end="", flush=True)
    return papers
