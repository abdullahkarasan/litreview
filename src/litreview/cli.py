"""Command-line interface for litreview.

Usage
-----
    litreview "federated learning privacy"
    litreview "CRISPR" --year-start 2022 --sources semantic_scholar arxiv
    litreview "climate change AI" --output-dir ./results --max 200
"""

from __future__ import annotations

import argparse
import sys


def main() -> None:
    """Entry point registered as the ``litreview`` console script."""
    parser = argparse.ArgumentParser(
        prog="litreview",
        description="Multi-source academic literature review (11 free APIs).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  litreview "machine learning fairness"
  litreview "CRISPR gene editing" --year-start 2022 --year-end 2026
  litreview "federated learning" --sources semantic_scholar arxiv openalex
  litreview "transformer models" --output-dir ./results --max 200 --no-debug
        """,
    )
    parser.add_argument("keyword", help="Topic to search (quote multi-word topics)")
    parser.add_argument(
        "--year-start", type=int, default=2020, metavar="YEAR",
        help="Earliest publication year (default: 2020)",
    )
    parser.add_argument(
        "--year-end", type=int, default=2026, metavar="YEAR",
        help="Latest publication year (default: 2026)",
    )
    parser.add_argument(
        "--max", type=int, default=100, dest="max_per_query", metavar="N",
        help="Max results per source (default: 100)",
    )
    parser.add_argument(
        "--output-dir", default=None, metavar="DIR",
        help="Folder for .json output (default: current directory)",
    )
    parser.add_argument(
        "--excel", action="store_true",
        help="Also save a styled .xlsx spreadsheet (default: JSON only)",
    )
    parser.add_argument(
        "--sources", nargs="+", default=None, metavar="SOURCE",
        help=(
            "Sources to search (default: 9 free sources, no API key). "
            "semantic_scholar and core require free API keys — you will be prompted."
        ),
    )
    parser.add_argument(
        "--semantic-scholar-key", default=None, metavar="KEY",
        help="Semantic Scholar API key (or set SEMANTIC_SCHOLAR_API_KEY)",
    )
    parser.add_argument(
        "--core-key", default=None, metavar="KEY",
        help="CORE API key (or set CORE_API_KEY)",
    )
    parser.add_argument(
        "--no-debug", action="store_false", dest="debug",
        help="Suppress per-source progress output",
    )

    args = parser.parse_args()

    from litreview.api import review  # late import so CLI starts fast

    papers, stats = review(
        args.keyword,
        year_start=args.year_start,
        year_end=args.year_end,
        max_per_query=args.max_per_query,
        output_dir=args.output_dir,
        sources=args.sources,
        semantic_scholar_api_key=args.semantic_scholar_key,
        core_api_key=args.core_key,
        excel=args.excel,
        debug=args.debug,
    )

    sys.exit(0 if papers else 1)


if __name__ == "__main__":
    main()
