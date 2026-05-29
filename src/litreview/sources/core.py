"""CORE API (requires free CORE_API_KEY)."""

from __future__ import annotations

from typing import List

import requests

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import append_if_match, plan_query


def search_core(plan: SearchPlan, settings: Settings) -> List[Paper]:
    query = plan_query(plan, "core")
    if not query:
        return []

    api_key = (settings.core_api_key or "").strip()
    if not api_key:
        if settings.debug:
            print("skip(no CORE_API_KEY) ", end="", flush=True)
        return []

    papers: List[Paper] = []
    headers = {"Authorization": f"Bearer {api_key}"}
    params = {
        "q": query,
        "limit": min(settings.max_per_query, 50),
        "yearPublished": f"{settings.year_start}-{settings.year_end}",
    }
    try:
        r = requests.get(
            "https://api.core.ac.uk/v3/search/works",
            params=params,
            headers=headers,
            timeout=25,
        )
        if r.status_code != 200:
            print(f"err:{r.status_code} ", end="", flush=True)
            return papers
        for item in r.json().get("results", []):
            year = item.get("yearPublished")
            if year:
                try:
                    year = int(year)
                except (TypeError, ValueError):
                    year = None
            authors = item.get("authors", [])
            names = [a if isinstance(a, str) else a.get("name", "") for a in authors[:5]]
            auth = f"{names[0]} et al." if len(names) > 3 else ", ".join(n for n in names if n)
            append_if_match(
                papers,
                settings,
                plan,
                title=item.get("title", ""),
                authors=auth,
                year=year,
                venue=item.get("publisher", "") or "CORE",
                abstract=item.get("abstract", "") or "",
                url=item.get("downloadUrl", "") or item.get("sourceFulltextUrls", [""])[0] if item.get("sourceFulltextUrls") else "",
                doi=item.get("doi", "") or "",
                citations=int(item.get("citationCount") or 0),
                source="CORE",
            )
    except Exception:
        print("fail ", end="", flush=True)
    return papers
