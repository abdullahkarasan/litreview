"""DOAJ API (Directory of Open Access Journals — free)."""

from __future__ import annotations

from typing import List

import requests

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import append_if_match, plan_query


def search_doaj(plan: SearchPlan, settings: Settings) -> List[Paper]:
    query = plan_query(plan, "doaj")
    if not query:
        return []

    papers: List[Paper] = []
    try:
        r = requests.get(
            f"https://doaj.org/api/search/articles/{requests.utils.quote(query)}",
            params={"pageSize": min(settings.max_per_query, 50)},
            timeout=25,
        )
        if r.status_code != 200:
            print(f"err:{r.status_code} ", end="", flush=True)
            return papers
        for item in r.json().get("results", []):
            bib = item.get("bibjson", {})
            title = bib.get("title", "")
            year = bib.get("year")
            if year:
                try:
                    year = int(year)
                except (TypeError, ValueError):
                    year = None
            authors = bib.get("author", [])
            names = [a.get("name", "") for a in authors if a.get("name")]
            auth = f"{names[0]} et al." if len(names) > 3 else ", ".join(names)
            journal = (bib.get("journal") or {}).get("title", "")
            links = bib.get("link", [])
            url = links[0].get("url", "") if links else ""
            doi = (bib.get("identifier") or [{}])[0]
            if isinstance(doi, dict):
                doi_val = doi.get("id", "") if doi.get("type") == "doi" else ""
            else:
                doi_val = ""
            for ident in bib.get("identifier", []):
                if ident.get("type") == "doi":
                    doi_val = ident.get("id", "")
                    break
            abstract = bib.get("abstract", "") or ""
            append_if_match(
                papers,
                settings,
                plan,
                title=title,
                authors=auth,
                year=year,
                venue=journal,
                abstract=abstract,
                url=url,
                doi=doi_val,
                citations=0,
                source="DOAJ",
            )
    except Exception:
        print("fail ", end="", flush=True)
    return papers
