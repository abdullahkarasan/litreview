"""DBLP API (free, CS-focused bibliography)."""

from __future__ import annotations

from typing import List

import requests

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import append_if_match, plan_query


def search_dblp(plan: SearchPlan, settings: Settings) -> List[Paper]:
    query = plan_query(plan, "dblp")
    if not query:
        return []

    papers: List[Paper] = []
    params = {
        "q": query,
        "h": min(settings.max_per_query, 100),
        "format": "json",
    }
    try:
        r = requests.get(
            "https://dblp.org/search/publ/api",
            params=params,
            timeout=25,
        )
        if r.status_code != 200:
            print(f"err:{r.status_code} ", end="", flush=True)
            return papers
        hits = r.json().get("result", {}).get("hits", {}).get("hit", [])
        if isinstance(hits, dict):
            hits = [hits]
        for hit in hits:
            info = hit.get("info", {})
            title = info.get("title", "")
            if isinstance(title, dict):
                title = title.get("#text", "") or str(title)
            year = None
            if info.get("year"):
                try:
                    year = int(info["year"])
                except (TypeError, ValueError):
                    pass
            authors = info.get("authors", {}).get("author", [])
            if isinstance(authors, str):
                names = [authors]
            elif isinstance(authors, dict):
                names = [authors.get("text", authors.get("#text", ""))]
            else:
                names = []
                for a in authors:
                    if isinstance(a, str):
                        names.append(a)
                    elif isinstance(a, dict):
                        names.append(a.get("text", a.get("#text", "")))
            auth = f"{names[0]} et al." if len(names) > 3 else ", ".join(n for n in names if n)
            venue = info.get("venue", "") or info.get("journal", "")
            url = info.get("ee", "") or info.get("url", "")
            doi = ""
            if url and "doi.org" in url:
                doi = url.split("doi.org/")[-1].split("?")[0]
            append_if_match(
                papers,
                settings,
                plan,
                title=title,
                authors=auth,
                year=year,
                venue=str(venue),
                abstract="",
                url=url if isinstance(url, str) else str(url),
                doi=doi,
                citations=0,
                source="DBLP",
            )
    except Exception:
        print("fail ", end="", flush=True)
    return papers
