"""HAL open archive API (free, French/international open access)."""

from __future__ import annotations

from typing import List

import requests

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import append_if_match, plan_query


def search_hal(plan: SearchPlan, settings: Settings) -> List[Paper]:
    query = plan_query(plan, "hal")
    if not query:
        return []

    papers: List[Paper] = []
    params = {
        "q": query,
        "rows": min(settings.max_per_query, 50),
        "wt": "json",
        "fl": "title_s,abstract_s,authFullName_s,publicationDate_s,journalTitle_s,doiId_s,uri_s,citationRef_s",
    }
    try:
        r = requests.get(
            "https://api.archives-ouvertes.fr/search/",
            params=params,
            timeout=25,
        )
        if r.status_code != 200:
            print(f"err:{r.status_code} ", end="", flush=True)
            return papers
        docs = r.json().get("response", {}).get("docs", [])
        for doc in docs:
            title_l = doc.get("title_s", [])
            title = title_l[0] if title_l else ""
            abstract_l = doc.get("abstract_s", [])
            abstract = abstract_l[0] if abstract_l else ""
            authors_l = doc.get("authFullName_s", [])
            auth = ", ".join(authors_l[:3])
            if len(authors_l) > 3:
                auth = f"{authors_l[0]} et al."
            year = None
            dates = doc.get("publicationDate_s", [])
            if dates:
                try:
                    year = int(str(dates[0])[:4])
                except ValueError:
                    pass
            journal_l = doc.get("journalTitle_s", [])
            venue = journal_l[0] if journal_l else "HAL"
            doi_l = doc.get("doiId_s", [])
            doi = doi_l[0] if doi_l else ""
            uri_l = doc.get("uri_s", [])
            url = uri_l[0] if uri_l else ""
            citations = 0
            cite_l = doc.get("citationRef_s", [])
            if cite_l:
                try:
                    citations = int(cite_l[0])
                except (TypeError, ValueError):
                    pass
            append_if_match(
                papers,
                settings,
                plan,
                title=title,
                authors=auth,
                year=year,
                venue=venue,
                abstract=abstract,
                url=url,
                doi=doi,
                citations=citations,
                source="HAL",
            )
    except Exception:
        print("fail ", end="", flush=True)
    return papers
