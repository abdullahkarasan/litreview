"""Europe PMC REST API (free, biomedical + increasingly CS preprints)."""

from __future__ import annotations

from typing import List

import requests

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import append_if_match, plan_query


def search_europe_pmc(plan: SearchPlan, settings: Settings) -> List[Paper]:
    query = plan_query(plan, "europe_pmc")
    if not query:
        return []

    papers: List[Paper] = []
    params = {
        "query": query,
        "format": "json",
        "pageSize": min(settings.max_per_query, 100),
        "sort": "CITED desc",
    }
    try:
        r = requests.get(
            "https://www.ebi.ac.uk/europepmcs/webservices/rest/search",
            params=params,
            timeout=25,
        )
        if r.status_code != 200:
            print(f"err:{r.status_code} ", end="", flush=True)
            return papers
        results = r.json().get("resultList", {}).get("result", [])
        for item in results:
            year = None
            pub_year = item.get("pubYear")
            if pub_year:
                try:
                    year = int(pub_year)
                except ValueError:
                    pass
            auth = item.get("authorString", "")
            doi = item.get("doi", "")
            pmid = item.get("pmid", "")
            url = item.get("fullTextUrlList", {}).get("fullTextUrl", [])
            link = ""
            if isinstance(url, list) and url:
                link = url[0].get("url", "")
            elif isinstance(url, dict):
                link = url.get("url", "")
            if not link and pmid:
                link = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
            append_if_match(
                papers,
                settings,
                plan,
                title=item.get("title", ""),
                authors=auth,
                year=year,
                venue=item.get("journalTitle", "") or item.get("journalInfo", {}).get("journal", {}).get("title", ""),
                abstract=item.get("abstractText", "") or "",
                url=link,
                doi=doi,
                citations=int(item.get("citedByCount") or 0),
                source="Europe PMC",
            )
    except Exception:
        print("fail ", end="", flush=True)
    return papers
