"""API keys required for Semantic Scholar and CORE."""

from __future__ import annotations

import getpass
import os
import sys
from typing import Dict, List, Tuple

from litreview.config import Settings

# source_key -> (env_var, display name, signup URL)
KEY_REQUIRED: Dict[str, Tuple[str, str, str]] = {
    "semantic_scholar": (
        "SEMANTIC_SCHOLAR_API_KEY",
        "Semantic Scholar",
        "https://www.semanticscholar.org/product/api",
    ),
    "core": (
        "CORE_API_KEY",
        "CORE",
        "https://core.ac.uk/services/api",
    ),
}

KEYLESS_DEFAULT_SOURCES = [
    "arxiv",
    "openalex",
    "crossref",
    "europe_pmc",
    "pubmed",
    "dblp",
    "doaj",
    "hal",
    "zenodo",
]


def ensure_source_api_keys(
    settings: Settings,
    active_source_keys: List[str],
    *,
    prompt: bool = True,
) -> None:
    """Ensure API keys are set for key-gated sources in *active_source_keys*."""
    needed = [k for k in active_source_keys if k in KEY_REQUIRED]
    if not needed:
        return

    for source_key in needed:
        env_var, label, signup_url = KEY_REQUIRED[source_key]
        current = _get_key(settings, source_key)
        if current:
            continue

        env_val = os.getenv(env_var, "").strip()
        if env_val:
            _set_key(settings, source_key, env_val)
            continue

        if not prompt or not sys.stdin.isatty():
            raise ValueError(
                f"{label} requires {env_var}. "
                f"Get a free key at {signup_url} then set:\n"
                f"  export {env_var}=your_key_here"
            )

        print(f"\n{label} requires a free API key.")
        print(f"Sign up: {signup_url}")
        typed = getpass.getpass(f"Enter {env_var}: ").strip()
        if not typed:
            raise ValueError(f"{env_var} is required when using {label}.")
        _set_key(settings, source_key, typed)
        os.environ[env_var] = typed


def _get_key(settings: Settings, source_key: str) -> str:
    if source_key == "semantic_scholar":
        return (settings.semantic_scholar_api_key or "").strip()
    if source_key == "core":
        return (settings.core_api_key or "").strip()
    return ""


def _set_key(settings: Settings, source_key: str, value: str) -> None:
    if source_key == "semantic_scholar":
        settings.semantic_scholar_api_key = value
    elif source_key == "core":
        settings.core_api_key = value
