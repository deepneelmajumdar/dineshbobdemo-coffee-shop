"""
IBM Research Agent — Reference Manager module.
Organises, deduplicates, and exports citations in multiple formats.
"""

import json
import logging
import os
from typing import Dict, List, Optional

from literature_search import Paper

logger = logging.getLogger(__name__)


class ReferenceManager:
    """
    Maintains an in-memory reference library and exports to
    JSON, BibTeX, and plain-text APA/IEEE formats.
    """

    def __init__(self):
        self._refs: Dict[str, Paper] = {}  # citation_key → Paper

    # ------------------------------------------------------------------
    # Collection management
    # ------------------------------------------------------------------

    def add(self, paper: Paper) -> None:
        """Add a paper to the reference library (deduplicated by URL)."""
        key = paper.citation_key
        # Avoid duplicate keys
        if key in self._refs:
            key = f"{key}_{len(self._refs)}"
            paper.citation_key = key
        self._refs[key] = paper
        logger.debug("Added reference: %s", key)

    def add_many(self, papers: List[Paper]) -> None:
        for paper in papers:
            self.add(paper)

    def remove(self, citation_key: str) -> bool:
        if citation_key in self._refs:
            del self._refs[citation_key]
            return True
        return False

    def clear(self) -> None:
        self._refs.clear()

    @property
    def count(self) -> int:
        return len(self._refs)

    def all_papers(self) -> List[Paper]:
        return list(self._refs.values())

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def to_bibtex(self) -> str:
        """Export the library as BibTeX."""
        lines = []
        for key, paper in self._refs.items():
            authors_bib = " and ".join(paper.authors)
            year = paper.published[:4]
            doi_line = f"  doi       = {{{paper.doi}}},\n" if paper.doi else ""
            entry = (
                f"@article{{{key},\n"
                f"  title     = {{{paper.title}}},\n"
                f"  author    = {{{authors_bib}}},\n"
                f"  year      = {{{year}}},\n"
                f"  url       = {{{paper.url}}},\n"
                f"{doi_line}"
                f"}}\n"
            )
            lines.append(entry)
        return "\n".join(lines)

    def to_apa_list(self) -> str:
        """Export as a numbered APA reference list."""
        entries = []
        for i, paper in enumerate(self._refs.values(), 1):
            entries.append(f"[{i}] {paper.to_citation('apa')}")
        return "\n".join(entries)

    def to_ieee_list(self) -> str:
        """Export as a numbered IEEE reference list."""
        entries = []
        for i, paper in enumerate(self._refs.values(), 1):
            entries.append(f"[{i}] {paper.to_citation('ieee')}")
        return "\n".join(entries)

    def to_json(self) -> str:
        """Export as JSON (suitable for database storage)."""
        data = []
        for paper in self._refs.values():
            data.append({
                "citation_key": paper.citation_key,
                "title": paper.title,
                "authors": paper.authors,
                "abstract": paper.abstract,
                "published": paper.published,
                "url": paper.url,
                "pdf_url": paper.pdf_url,
                "doi": paper.doi,
                "categories": paper.categories,
                "source": paper.source,
            })
        return json.dumps(data, indent=2)

    def save(self, output_dir: str, base_name: str = "references") -> Dict[str, str]:
        """
        Save references to disk in BibTeX, APA, and JSON formats.
        Returns a dict of {format: filepath}.
        """
        os.makedirs(output_dir, exist_ok=True)
        paths = {}

        bib_path = os.path.join(output_dir, f"{base_name}.bib")
        with open(bib_path, "w", encoding="utf-8") as f:
            f.write(self.to_bibtex())
        paths["bibtex"] = bib_path

        apa_path = os.path.join(output_dir, f"{base_name}_apa.txt")
        with open(apa_path, "w", encoding="utf-8") as f:
            f.write(self.to_apa_list())
        paths["apa"] = apa_path

        json_path = os.path.join(output_dir, f"{base_name}.json")
        with open(json_path, "w", encoding="utf-8") as f:
            f.write(self.to_json())
        paths["json"] = json_path

        logger.info("References saved to: %s", output_dir)
        return paths
