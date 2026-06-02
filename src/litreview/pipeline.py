"""Orchestrate multi-source search, dedup, filter, and export."""

from __future__ import annotations

import io
import time
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple
from contextlib import redirect_stdout

from litreview.api_keys import ensure_source_api_keys
from litreview.config import Settings, load_settings
from litreview.dedup import deduplicate, filter_relevant
from litreview.export import HAS_OPENPYXL, export_excel, export_json
from litreview.models import Paper, SearchPlan
from litreview.sources import get_active_sources


def run_search(
    settings: Optional[Settings] = None,
    *,
    config_path: Optional[Path] = None,
    output_dir: Optional[Path] = None,
) -> Tuple[List[Paper], dict]:
    """
    Run the full literature search pipeline.

    Returns (relevant_papers, stats_dict).
    """
    settings = settings or load_settings(config_path)
    output_dir = Path(output_dir or Path.cwd()).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    plans = [SearchPlan.from_dict(p) for p in settings.search_plans]
    sources = get_active_sources(settings)
    source_keys = [key for _, _, key in sources]
    ensure_source_api_keys(settings, source_keys)
    source_names = [name for name, _, _ in sources]

    print("=" * 70)
    print("  Literature Review Search (free sources)")
    print(f"  Active sources ({len(sources)}): {', '.join(source_names)}")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"  Required in title: {' OR '.join(settings.required_title_terms)}")
    print(f"  Categories: {len(plans)} | Year: {settings.year_start}-{settings.year_end}")
    print("=" * 70)

    all_papers: List[Paper] = []
    totals: dict = {}

    for qi, plan in enumerate(plans, 1):
        print(f"\n{'=' * 70}")
        print(f"[{qi}/{len(plans)}] {plan.category}")
        print(f"{'=' * 70}")

        for name, func, key in sources:
            print(f"  {name:18s} ... ", end="", flush=True)
            try:
                # Suppress per-source inline error fragments like "err:404"/"fail:..."
                # so each source line ends with a clean numeric count.
                with redirect_stdout(io.StringIO()):
                    ps = func(plan, settings)
                print(f"{len(ps):3d}")
            except Exception as e:
                ps = []
                print(f"{0:3d}")
            all_papers.extend(ps)
            totals[name] = totals.get(name, 0) + len(ps)
            time.sleep(settings.get_delay(key))

    print(f"\n{'=' * 70}")
    print(f"  Raw total: {len(all_papers)}")
    unique = deduplicate(all_papers)
    print(f"  After dedup: {len(unique)} (removed {len(all_papers) - len(unique)} duplicates)")

    relevant = filter_relevant(unique, verbose=settings.debug)
    print(f"  After final filter: {len(relevant)}")

    print("\n  Papers per source (after title filtering):")
    for src, cnt in sorted(totals.items(), key=lambda x: -x[1]):
        status = "OK" if cnt > 0 else "NONE"
        print(f"    {src:18s} {cnt:4d}  [{status}]")

    stats = {
        "totals_by_source": totals,
        "raw": len(all_papers),
        "unique": len(unique),
        "relevant": len(relevant),
        "sources": source_names,
    }

    if relevant:
        base = output_dir / settings.output_basename
        json_path = export_json(relevant, base.with_suffix(".json"))
        print(f"\n  [SAVED] {json_path}")
        if settings.export_excel:
            if not HAS_OPENPYXL:
                print(
                    "\n  [SKIP] Excel export needs openpyxl. "
                    "Install with: pip install \"litreview-search[excel]\""
                )
            else:
                xlsx_path = export_excel(relevant, base.with_suffix(".xlsx"))
                print(f"  [SAVED] {xlsx_path}")

        print("\n  TOP 15 BY CITATIONS:")
        for i, p in enumerate(sorted(relevant, key=lambda x: x.citations, reverse=True)[:15], 1):
            print(f"  {i:2d}. [{p.year}] Cit:{p.citations:>5}  {p.title[:65]}")
            print(f"      {p.source[:40]} | {p.category}")
    else:
        print("\n  [WARNING] No papers found. Check queries and network.")

    print(f"\n{'=' * 70}")
    print(f"  DONE: {len(relevant)} papers")
    print("=" * 70)

    return relevant, stats
