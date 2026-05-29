"""
Free academic search sources (no Scopus, IEEE, or paid Elsevier APIs).

Each entry: (display name, search function, config key for delays / enable).
"""

from __future__ import annotations

from typing import Callable, List, Tuple

from litreview.api_keys import KEYLESS_DEFAULT_SOURCES
from litreview.config import Settings
from litreview.models import Paper, SearchPlan
from litreview.sources.arxiv_source import search_arxiv
from litreview.sources.core import search_core
from litreview.sources.crossref import search_crossref
from litreview.sources.dblp import search_dblp
from litreview.sources.doaj import search_doaj
from litreview.sources.europe_pmc import search_europe_pmc
from litreview.sources.hal import search_hal
from litreview.sources.openalex import search_openalex
from litreview.sources.pubmed import search_pubmed
from litreview.sources.semantic_scholar import search_semantic_scholar
from litreview.sources.zenodo import search_zenodo

SearchFunc = Callable[[SearchPlan, Settings], List[Paper]]

# (display name, function, settings key for request_delays / enabled_sources)
SOURCE_REGISTRY: List[Tuple[str, SearchFunc, str]] = [
    ("Semantic Scholar", search_semantic_scholar, "semantic_scholar"),
    ("arXiv", search_arxiv, "arxiv"),
    ("OpenAlex", search_openalex, "openalex"),
    ("Crossref", search_crossref, "crossref"),
    ("Europe PMC", search_europe_pmc, "europe_pmc"),
    ("PubMed", search_pubmed, "pubmed"),
    ("DBLP", search_dblp, "dblp"),
    ("DOAJ", search_doaj, "doaj"),
    ("HAL", search_hal, "hal"),
    ("Zenodo", search_zenodo, "zenodo"),
    ("CORE", search_core, "core"),
]


def get_active_sources(settings: Settings) -> List[Tuple[str, SearchFunc, str]]:
    """Filter registry by settings.enabled_sources (if set)."""
    if not settings.enabled_sources:
        allowed = set(KEYLESS_DEFAULT_SOURCES)
    else:
        allowed = {s.strip().lower() for s in settings.enabled_sources}
    return [
        (name, func, key)
        for name, func, key in SOURCE_REGISTRY
        if key.lower() in allowed or name.lower().replace(" ", "_") in allowed
    ]


# Backward compatibility
FREE_SOURCES = [(name, func) for name, func, _ in SOURCE_REGISTRY]

__all__ = [
    "FREE_SOURCES",
    "SOURCE_REGISTRY",
    "get_active_sources",
    "search_arxiv",
    "search_core",
    "search_crossref",
    "search_dblp",
    "search_doaj",
    "search_europe_pmc",
    "search_hal",
    "search_openalex",
    "search_pubmed",
    "search_semantic_scholar",
    "search_zenodo",
]
