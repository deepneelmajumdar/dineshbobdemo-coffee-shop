"""
IBM Research Agent — Literature Search module.
Fetches papers from arXiv using the `arxiv` Python SDK.
"""

import logging
from dataclasses import dataclass, field
from typing import List, Optional

import arxiv

from config import IBMConfig

logger = logging.getLogger(__name__)


@dataclass
class Paper:
    """Represents a single research paper."""
    title: str
    authors: List[str]
    abstract: str
    published: str
    url: str
    pdf_url: str
    source: str = "arXiv"
    doi: Optional[str] = None
    categories: List[str] = field(default_factory=list)
    citation_key: str = ""

    def __post_init__(self):
        if not self.citation_key and self.authors and self.published:
            first_author_last = self.authors[0].split()[-1] if self.authors else "Unknown"
            year = self.published[:4]
            short_title = self.title.split()[0] if self.title else "Paper"
            self.citation_key = f"{first_author_last}{year}{short_title}"

    def to_citation(self, style: str = "apa") -> str:
        """Format a basic citation string."""
        authors_str = ", ".join(self.authors[:3])
        if len(self.authors) > 3:
            authors_str += " et al."
        year = self.published[:4]
        if style == "apa":
            return f"{authors_str} ({year}). {self.title}. {self.url}"
        # IEEE fallback
        return f"{authors_str}, \"{self.title},\" {year}. [Online]. Available: {self.url}"


class LiteratureSearcher:
    """
    Searches arXiv for academic papers matching a research query.
    Uses the IBM Cloud Lite–compatible arXiv public API (no key required).
    """

    def __init__(self, max_results: Optional[int] = None):
        self.max_results = max_results or IBMConfig.MAX_PAPERS
        self._client = arxiv.Client(
            page_size=self.max_results,
            delay_seconds=3,
            num_retries=3,
        )

    def search(self, query: str, sort_by: str = "relevance") -> List[Paper]:
        """
        Search arXiv for papers matching *query*.

        Parameters
        ----------
        query     : Natural-language or keyword query string.
        sort_by   : 'relevance' | 'lastUpdatedDate' | 'submittedDate'
        """
        sort_map = {
            "relevance": arxiv.SortCriterion.Relevance,
            "lastUpdatedDate": arxiv.SortCriterion.LastUpdatedDate,
            "submittedDate": arxiv.SortCriterion.SubmittedDate,
        }
        criterion = sort_map.get(sort_by, arxiv.SortCriterion.Relevance)

        logger.info("Searching arXiv for: '%s' (max=%d)", query, self.max_results)

        search = arxiv.Search(
            query=query,
            max_results=self.max_results,
            sort_by=criterion,
        )

        papers: List[Paper] = []
        for result in self._client.results(search):
            paper = Paper(
                title=result.title,
                authors=[str(a) for a in result.authors],
                abstract=result.summary.replace("\n", " "),
                published=str(result.published.date()),
                url=result.entry_id,
                pdf_url=result.pdf_url,
                doi=result.doi,
                categories=result.categories,
            )
            papers.append(paper)
            logger.debug("  Found: %s", paper.title[:80])

        logger.info("Retrieved %d papers.", len(papers))
        return papers

    def search_by_keywords(self, keywords: List[str], operator: str = "AND") -> List[Paper]:
        """Convenience wrapper to search with multiple keywords."""
        joined = f" {operator} ".join(keywords)
        return self.search(joined)
