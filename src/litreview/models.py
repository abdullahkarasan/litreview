"""Shared data models."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class SearchPlan:
    """One search category with per-source query strings."""

    category: str
    default_query: str = ""
    semantic_scholar: str = ""
    arxiv: str = ""
    openalex: str = ""
    crossref: str = ""
    europe_pmc: str = ""
    pubmed: str = ""
    dblp: str = ""
    doaj: str = ""
    hal: str = ""
    zenodo: str = ""
    core: str = ""

    def query_for(self, source_key: str) -> str:
        val = getattr(self, source_key, "") or ""
        if isinstance(val, str) and val.strip():
            return val.strip()
        if self.default_query.strip():
            return self.default_query.strip()
        return ""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SearchPlan":
        return cls(
            category=data["category"],
            default_query=data.get("default_query", ""),
            semantic_scholar=data.get("semantic_scholar", data.get("ss", "")),
            arxiv=data.get("arxiv", ""),
            openalex=data.get("openalex", ""),
            crossref=data.get("crossref", ""),
            europe_pmc=data.get("europe_pmc", ""),
            pubmed=data.get("pubmed", ""),
            dblp=data.get("dblp", ""),
            doaj=data.get("doaj", ""),
            hal=data.get("hal", ""),
            zenodo=data.get("zenodo", ""),
            core=data.get("core", ""),
        )


@dataclass
class Paper:
    title: str
    authors: str = ""
    year: Optional[int] = None
    venue: str = ""
    abstract: str = ""
    url: str = ""
    doi: str = ""
    citations: int = 0
    source: str = ""
    category: str = ""
    required_title_terms: List[str] = field(default_factory=list)
    relevance_rag_terms: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.title = (self.title or "").strip()
        self.authors = (self.authors or "").strip()
        self.venue = (self.venue or "").strip()
        self.abstract = (self.abstract or "").strip()
        if len(self.abstract) > 500:
            self.abstract = self.abstract[:500] + "..."
        self.url = (self.url or "").strip()
        self.doi = (self.doi or "").strip()

    @property
    def key(self) -> str:
        return re.sub(r"[^a-z0-9 ]", "", self.title.lower()).strip()

    @staticmethod
    def _term_in_text(term: str, text: str) -> bool:
        t = term.lower().strip()
        if not t:
            return False
        if len(t) <= 3 or t in {"ai", "ml", "llm"}:
            return bool(re.search(rf"\b{re.escape(t)}\b", text))
        return t in text

    def has_required_title_term(self) -> bool:
        if not self.required_title_terms:
            return True
        title_lower = self.title.lower()
        return any(self._term_in_text(term, title_lower) for term in self.required_title_terms)

    def is_relevant(self) -> bool:
        if not self.required_title_terms and not self.relevance_rag_terms:
            return True
        if self.required_title_terms and not self.has_required_title_term():
            return False
        if not self.relevance_rag_terms:
            return True
        text = (self.title + " " + self.abstract).lower()

        # RAG YAML configs: keep legacy OR matching
        if any("retrieval" in t.lower() for t in self.relevance_rag_terms):
            has_rag = any(t.lower() in text for t in self.relevance_rag_terms)
            if not has_rag:
                has_rag = (
                    "rag" in self.title.lower()
                    and ("generation" in text or "retriev" in text)
                )
            return has_rag

        # General queries: require most substantive terms (reduces loose matches)
        terms = [t for t in self.relevance_rag_terms if len(t.strip()) >= 3]
        if not terms:
            return True
        matches = sum(1 for t in terms if self._term_in_text(t, text))
        if len(terms) == 1:
            return matches >= 1
        needed = max(2, (len(terms) + 1) // 2)
        return matches >= needed

    def to_dict(self) -> Dict[str, Any]:
        return {
            "Title": self.title,
            "Authors": self.authors,
            "Year": self.year,
            "Venue": self.venue,
            "Citations": self.citations,
            "Category": self.category,
            "Source": self.source,
            "DOI": self.doi,
            "URL": self.url,
            "Abstract": self.abstract,
        }
