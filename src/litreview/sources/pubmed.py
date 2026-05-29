"""PubMed / NCBI E-utilities (free; optional NCBI_API_KEY for higher limits)."""

from __future__ import annotations

import os
import time
import xml.etree.ElementTree as ET
from typing import List

import requests

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import append_if_match, plan_query


def _ncbi_params() -> dict:
    p: dict = {}
    key = os.getenv("NCBI_API_KEY", "").strip()
    if key:
        p["api_key"] = key
    email = os.getenv("NCBI_EMAIL", "").strip()
    if email:
        p["email"] = email
    return p


def _text(el) -> str:
    if el is None:
        return ""
    return "".join(el.itertext()).strip()


def search_pubmed(plan: SearchPlan, settings: Settings) -> List[Paper]:
    query = plan_query(plan, "pubmed")
    if not query:
        return []

    papers: List[Paper] = []
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    common = _ncbi_params()

    try:
        r = requests.get(
            f"{base}/esearch.fcgi",
            params={
                **common,
                "db": "pubmed",
                "term": query,
                "retmax": min(settings.max_per_query, 100),
                "retmode": "json",
                "sort": "relevance",
            },
            timeout=25,
        )
        if r.status_code != 200:
            print(f"err:{r.status_code} ", end="", flush=True)
            return papers
        ids = r.json().get("esearchresult", {}).get("idlist", [])
        if not ids:
            return papers

        time.sleep(0.35)
        r2 = requests.get(
            f"{base}/efetch.fcgi",
            params={
                **common,
                "db": "pubmed",
                "id": ",".join(ids[:50]),
                "retmode": "xml",
            },
            timeout=45,
        )
        if r2.status_code != 200:
            print(f"err:{r2.status_code} ", end="", flush=True)
            return papers

        root = ET.fromstring(r2.content)
        for article in root.findall(".//PubmedArticle"):
            medline = article.find(".//MedlineCitation")
            if medline is None:
                continue
            art = medline.find("Article")
            if art is None:
                continue
            title = _text(art.find("ArticleTitle"))
            abstract_parts = art.findall(".//AbstractText")
            abstract = " ".join(_text(a) for a in abstract_parts)

            authors = []
            for au in art.findall(".//Author"):
                last = _text(au.find("LastName"))
                fore = _text(au.find("ForeName"))
                if last:
                    authors.append(f"{fore} {last}".strip())
            auth = f"{authors[0]} et al." if len(authors) > 3 else ", ".join(authors)

            year = None
            dp = art.find(".//Journal/JournalIssue/PubDate/Year")
            if dp is not None and dp.text:
                try:
                    year = int(dp.text)
                except ValueError:
                    pass

            pmid_el = medline.find("PMID")
            pmid = pmid_el.text if pmid_el is not None else ""
            journal = _text(art.find(".//Journal/Title"))

            append_if_match(
                papers,
                settings,
                plan,
                title=title,
                authors=auth,
                year=year,
                venue=journal,
                abstract=abstract,
                url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
                doi="",
                citations=0,
                source="PubMed",
            )
    except Exception:
        print("fail ", end="", flush=True)
    return papers
