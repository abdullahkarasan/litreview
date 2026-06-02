"""arXiv API (free, no API key)."""

from __future__ import annotations

from typing import List

from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources._helpers import plan_query

try:
    import arxiv

    HAS_ARXIV = True
except ImportError:
    HAS_ARXIV = False


def search_arxiv(plan: SearchPlan, settings: Settings) -> List[Paper]:
    arxiv_query = plan_query(plan, "arxiv")
    if not HAS_ARXIV or not arxiv_query:
        if not HAS_ARXIV and settings.debug:
            print("[!] pip install arxiv ", end="", flush=True)
        return []

    papers: List[Paper] = []
    try:
        # arXiv returns 429/503 when requests are too fast; pace page fetches too.
        page_delay = max(3.0, settings.get_delay("arxiv"))
        client = arxiv.Client(
            page_size=100,
            delay_seconds=page_delay,
            num_retries=5,
        )
        search = arxiv.Search(
            query=arxiv_query,
            max_results=min(settings.max_per_query, 100),
            sort_by=arxiv.SortCriterion.Relevance,
        )
        for r in client.results(search):
            if r.published.year < settings.year_start:
                continue
            auth = (
                f"{r.authors[0]} et al."
                if len(r.authors) > 3
                else ", ".join(str(a) for a in r.authors)
            )
            paper = Paper(
                title=r.title,
                authors=auth,
                year=r.published.year,
                venue=f"arXiv [{', '.join(r.categories[:2])}]",
                abstract=r.summary,
                url=r.entry_id,
                doi=r.doi or "",
                citations=0,
                source="arXiv",
                category=plan.category,
                required_title_terms=settings.required_title_terms,
                relevance_rag_terms=settings.relevance_rag_terms,
            )
            if paper.has_required_title_term():
                papers.append(paper)
    except Exception as e:
        print(f"fail:{str(e)[:40]} ", end="", flush=True)
    return papers
