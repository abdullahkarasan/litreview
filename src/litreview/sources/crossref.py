"""Crossref REST API (free; polite pool via User-Agent mailto)."""

from __future__ import annotations

from typing import List

import requests

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import append_if_match, plan_query, polite_mailto


def search_crossref(plan: SearchPlan, settings: Settings) -> List[Paper]:
    query = plan_query(plan, "crossref")
    if not query:
        return []

    papers: List[Paper] = []
    mailto = polite_mailto("CROSSREF_MAILTO", "litreview-tool@users.noreply.github.com")
    headers = {"User-Agent": f"LitReview/0.1 (mailto:{mailto})"}
    params = {
        "query": query,
        "rows": min(settings.max_per_query, 100),
        "filter": f"from-pub-date:{settings.year_start},until-pub-date:{settings.year_end}",
        "select": "DOI,title,author,published,container-title,is-referenced-by-count,abstract",
    }
    try:
        r = requests.get(
            "https://api.crossref.org/works",
            params=params,
            headers=headers,
            timeout=25,
        )
        if r.status_code != 200:
            print(f"err:{r.status_code} ", end="", flush=True)
            return papers
        for item in r.json().get("message", {}).get("items", []):
            titles = item.get("title") or []
            title = titles[0] if titles else ""
            authors = item.get("author") or []
            names = [
                " ".join(
                    filter(
                        None,
                        [a.get("given", ""), a.get("family", "")],
                    )
                )
                for a in authors[:5]
            ]
            auth = f"{names[0]} et al." if len(names) > 3 else ", ".join(names)
            pub = item.get("published") or {}
            parts = (pub.get("date-parts") or [[]])[0]
            year = int(parts[0]) if parts else None
            venues = item.get("container-title") or []
            doi = item.get("DOI", "")
            append_if_match(
                papers,
                settings,
                plan,
                title=title,
                authors=auth,
                year=year,
                venue=venues[0] if venues else "",
                abstract=item.get("abstract", "") or "",
                url=f"https://doi.org/{doi}" if doi else "",
                doi=doi,
                citations=int(item.get("is-referenced-by-count") or 0),
                source="Crossref",
            )
    except Exception:
        print("fail ", end="", flush=True)
    return papers
