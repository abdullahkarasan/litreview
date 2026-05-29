"""Semantic Scholar Graph API (free; optional API key for higher rate limits)."""

from __future__ import annotations

import re
import time
from typing import List

import requests

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import plan_query


def _clean_query(query: str) -> str:
    clean = re.sub(r"title:\([^)]*\)", "", query)
    clean = re.sub(r"\b(AND|OR)\b", " ", clean)
    clean = clean.replace("(", " ").replace(")", " ").replace('"', "")
    return re.sub(r"\s+", " ", clean).strip()


def search_semantic_scholar(
    plan: SearchPlan,
    settings: Settings,
) -> List[Paper]:
    query = plan_query(plan, "semantic_scholar")
    if not query:
        return []

    clean = _clean_query(query)
    papers: List[Paper] = []
    headers = {}
    if not settings.semantic_scholar_api_key:
        print("skip(no SEMANTIC_SCHOLAR_API_KEY) ", end="", flush=True)
        return []

    headers["x-api-key"] = settings.semantic_scholar_api_key

    if settings.debug:
        print(f'q="{clean}" ', end="", flush=True)

    offset = 0
    limit = min(100, settings.max_per_query)
    url = "https://api.semanticscholar.org/graph/v1/paper/search"

    while offset < settings.max_per_query:
        params = {
            "query": clean,
            "offset": offset,
            "limit": limit,
            "fields": "title,url,year,citationCount,abstract,venue,authors,externalIds",
            "year": f"{settings.year_start}-{settings.year_end}",
        }

        response = None
        for attempt in range(3):
            try:
                r = requests.get(url, headers=headers, params=params, timeout=20)
            except Exception:
                print("fail ", end="", flush=True)
                return papers

            if r.status_code == 200:
                response = r
                break

            if r.status_code == 429:
                wait = 30 * (attempt + 1)
                print(f"RATE({wait}s) ", end="", flush=True)
                time.sleep(wait)
                continue

            if settings.debug:
                print(f"err:{r.status_code} ", end="", flush=True)
            return papers

        if response is None:
            print("skip(rate-limited) ", end="", flush=True)
            return papers

        data = response.json()
        batch = data.get("data", [])
        total = data.get("total", 0)
        if not batch:
            if settings.debug:
                print(f"[{len(papers)} final]", end=" ")
            return papers

        for item in batch:
            if not item.get("title"):
                continue
            al = item.get("authors", [])
            if len(al) > 3:
                auth = f"{al[0].get('name', '')} et al."
            else:
                auth = ", ".join(a.get("name", "") for a in al)
            ext = item.get("externalIds") or {}
            paper = Paper(
                title=item["title"],
                authors=auth,
                year=item.get("year"),
                venue=item.get("venue", ""),
                abstract=item.get("abstract", ""),
                url=item.get("url", ""),
                doi=ext.get("DOI", ""),
                citations=item.get("citationCount", 0),
                source="Semantic Scholar",
                category=plan.category,
                required_title_terms=settings.required_title_terms,
                relevance_rag_terms=settings.relevance_rag_terms,
            )
            if paper.has_required_title_term():
                papers.append(paper)

        if offset + len(batch) >= total or len(papers) >= settings.max_per_query:
            if settings.debug:
                print(f"[{len(papers)} final]", end=" ")
            return papers

        offset += limit
        time.sleep(max(1.0, settings.get_delay("semantic_scholar")))

    if settings.debug:
        print(f"[{len(papers)} final]", end=" ")
    return papers
