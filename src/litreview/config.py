"""Load settings from YAML and environment (no hardcoded API keys)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

PACKAGE_ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = PACKAGE_ROOT.parent / "config" / "rag_improvement.yaml"

DEFAULT_REQUEST_DELAYS: Dict[str, float] = {
    "semantic_scholar": 3.5,
    "arxiv": 10.0,  # arXiv rate-limits aggressively (429/503 if too fast)
    "openalex": 0.5,
    "crossref": 0.5,
    "europe_pmc": 0.5,
    "pubmed": 0.4,
    "dblp": 0.5,
    "doaj": 0.5,
    "hal": 0.5,
    "zenodo": 0.5,
    "core": 0.5,
}


@dataclass
class Settings:
    output_basename: str = "rag_retrieval_papers"
    year_start: int = 2024
    year_end: int = 2026
    max_per_query: int = 200
    debug: bool = True
    required_title_terms: List[str] = field(
        default_factory=lambda: [
            "enhance",
            "improve",
            "accuracy",
            "precision",
            "performance",
            "quality",
        ]
    )
    relevance_rag_terms: List[str] = field(
        default_factory=lambda: [
            "retrieval-augmented",
            "retrieval augmented",
        ]
    )
    semantic_scholar_api_key: Optional[str] = None
    core_api_key: Optional[str] = None
    request_delays: Dict[str, float] = field(default_factory=dict)
    enabled_sources: Optional[List[str]] = None
    search_plans: List[Dict[str, Any]] = field(default_factory=list)
    export_excel: bool = False

    def get_delay(self, source_key: str) -> float:
        if self.request_delays and source_key in self.request_delays:
            return float(self.request_delays[source_key])
        return DEFAULT_REQUEST_DELAYS.get(source_key, 1.0)

    @classmethod
    def from_yaml(cls, path: Path) -> "Settings":
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        return cls.from_dict(raw)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Settings":
        s = raw.get("settings", raw)
        plans = raw.get("search_plans", [])
        key = os.getenv("SEMANTIC_SCHOLAR_API_KEY", "").strip() or None
        core_key = os.getenv("CORE_API_KEY", "").strip() or None

        delays = dict(DEFAULT_REQUEST_DELAYS)
        yaml_delays = s.get("request_delays") or {}
        delays.update({k: float(v) for k, v in yaml_delays.items()})
        for legacy_key, legacy_attr in [
            ("semantic_scholar", "request_delay_semantic_scholar"),
            ("arxiv", "request_delay_arxiv"),
            ("openalex", "request_delay_openalex"),
        ]:
            if legacy_attr in s:
                delays[legacy_key] = float(s[legacy_attr])

        enabled = s.get("enabled_sources")
        if enabled is not None:
            enabled = list(enabled)

        return cls(
            output_basename=s.get("output_basename", "rag_retrieval_papers"),
            year_start=int(s.get("year_start", 2024)),
            year_end=int(s.get("year_end", 2026)),
            max_per_query=int(s.get("max_per_query", 200)),
            debug=bool(s.get("debug", True)),
            required_title_terms=list(
                s.get(
                    "required_title_terms",
                    [
                        "enhance",
                        "improve",
                        "accuracy",
                        "precision",
                        "performance",
                        "quality",
                    ],
                )
            ),
            relevance_rag_terms=list(
                s.get(
                    "relevance_rag_terms",
                    ["retrieval-augmented", "retrieval augmented"],
                )
            ),
            semantic_scholar_api_key=key,
            core_api_key=core_key,
            request_delays=delays,
            enabled_sources=enabled,
            search_plans=plans,
            export_excel=bool(s.get("export_excel", False)),
        )


def load_settings(config_path: Optional[Path] = None) -> "Settings":
    path = config_path or DEFAULT_CONFIG_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Config not found: {path}")
    return Settings.from_yaml(path)
