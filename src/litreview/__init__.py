"""litreview — one-line multi-source academic literature review.

Quick start
-----------
>>> from litreview import review
>>> papers, stats = review("federated learning privacy")

That single call searches 11 free academic APIs (Semantic Scholar, arXiv,
OpenAlex, Crossref, Europe PMC, PubMed, DBLP, DOAJ, HAL, Zenodo, CORE),
deduplicates results, and saves a JSON file in the current directory
(optional Excel with ``excel=True``).
"""

from litreview.api import review
from litreview.models import Paper, SearchPlan

__version__ = "0.1.1"
__all__ = ["review", "Paper", "SearchPlan", "__version__"]
