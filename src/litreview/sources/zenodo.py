"""Zenodo REST API (free open research repository)."""

from __future__ import annotations

from typing import List

import requests

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import append_if_match, plan_query


def search_zenodo(plan: SearchPlan, settings: Settings) -> List[Paper]:
    query = plan_query(plan, "zenodo")
    if not query:
        return []

    papers: List[Paper] = []
    params = {
        "q": query,
        "size": min(settings.max_per_query, 50),
        "sort": "bestmatch",
        "type": "publication",
    }
    try:
        r = requests.get(
            "https://zenodo.org/api/records",
            params=params,
            timeout=25,
        )
        if r.status_code != 200:
            print(f"err:{r.status_code} ", end="", flush=True)
            return papers
        for item in r.json().get("hits", {}).get("hits", []):
            meta = item.get("metadata", {})
            title = meta.get("title", "")
            year = None
            pub = meta.get("publication_date", "")
            if pub:
                try:
                    year = int(str(pub)[:4])
                except ValueError:
                    pass
            creators = meta.get("creators", [])
            names = [c.get("name", "") for c in creators if c.get("name")]
            auth = f"{names[0]} et al." if len(names) > 3 else ", ".join(names)
            abstract = meta.get("description", "") or ""
            doi = meta.get("doi", "")
            url = item.get("links", {}).get("html", "") or item.get("id", "")
            if url and not str(url).startswith("http"):
                url = f"https://zenodo.org/record/{url}"
            venue = (meta.get("journal") or {}).get("title", "") or "Zenodo"
            append_if_match(
                papers,
                settings,
                plan,
                title=title,
                authors=auth,
                year=year,
                venue=venue,
                abstract=abstract,
                url=str(url),
                doi=doi,
                citations=0,
                source="Zenodo",
            )
    except Exception:
        print("fail ", end="", flush=True)
    return papers
