"""Deduplicate papers by normalized title."""

from __future__ import annotations

from collections import OrderedDict
from typing import List

from litreview.models import Paper


def deduplicate(papers: List[Paper]) -> List[Paper]:
    seen: OrderedDict[str, Paper] = OrderedDict()
    for p in papers:
        k = p.key
        if not k or len(k) < 10:
            continue
        if k in seen:
            ex = seen[k]
            if p.citations > ex.citations:
                old_src = ex.source
                seen[k] = p
                if old_src not in p.source:
                    p.source = f"{p.source}, {old_src}"
            else:
                if p.source not in ex.source:
                    ex.source += f", {p.source}"
                if not ex.doi and p.doi:
                    ex.doi = p.doi
                if not ex.abstract and p.abstract:
                    ex.abstract = p.abstract
                if not ex.venue and p.venue:
                    ex.venue = p.venue
        else:
            seen[k] = p
    return list(seen.values())


def filter_relevant(papers: List[Paper], *, verbose: bool = True) -> List[Paper]:
    relevant = [p for p in papers if p.is_relevant()]
    removed = len(papers) - len(relevant)
    if verbose and removed > 0:
        print(f"  [Final relevance check] Removed {removed} papers without topic match")
    return relevant
