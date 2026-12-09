"""
IBM Research Agent — Data Extractor module.
Extracts structured data points (methods, datasets, metrics) from paper abstracts
using IBM Granite via watsonx.ai.
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional

from config import get_granite_model
from literature_search import Paper

logger = logging.getLogger(__name__)


EXTRACT_PROMPT = """<|system|>
You are a precise data extraction assistant powered by IBM Granite.
Extract structured information from the academic paper abstract below.
Return ONLY valid JSON — no markdown, no extra text.
<|user|>
Paper Title: {title}
Abstract: {abstract}

Extract the following fields (use null if not present):
{{
  "problem_statement": "...",
  "proposed_method": "...",
  "datasets_used": ["..."],
  "evaluation_metrics": ["..."],
  "key_results": ["..."],
  "limitations": "...",
  "future_work": "..."
}}
<|assistant|>
"""


class DataExtractor:
    """
    Uses IBM Granite to extract structured metadata from paper abstracts.
    """

    def __init__(self):
        self._model = None

    def _get_model(self):
        if self._model is None:
            logger.info("Connecting to IBM Granite for data extraction...")
            self._model = get_granite_model()
        return self._model

    def extract(self, paper: Paper) -> Dict[str, Any]:
        """
        Extract structured data from a single paper.
        Returns a dict with extracted fields plus paper metadata.
        """
        prompt = EXTRACT_PROMPT.format(
            title=paper.title,
            abstract=paper.abstract[:800],
        )
        logger.info("Extracting data from: %s", paper.title[:60])
        raw = self._get_model().generate_text(prompt=prompt)

        # Parse JSON safely
        extracted = self._parse_json(raw)
        extracted["title"] = paper.title
        extracted["url"] = paper.url
        extracted["published"] = paper.published
        return extracted

    def extract_many(self, papers: List[Paper]) -> List[Dict[str, Any]]:
        """Extract data from a list of papers."""
        results = []
        for i, paper in enumerate(papers, 1):
            logger.info("[%d/%d] Extracting structured data...", i, len(papers))
            results.append(self.extract(paper))
        return results

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_json(raw: str) -> Dict[str, Any]:
        """Attempt to parse a JSON block from the model output."""
        # Strip markdown code fences if present
        raw = re.sub(r"```(?:json)?", "", raw).strip("` \n")
        # Find the first {...} block
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError as exc:
                logger.warning("JSON parse error: %s", exc)
        # Return empty structure on failure
        return {
            "problem_statement": None,
            "proposed_method": None,
            "datasets_used": [],
            "evaluation_metrics": [],
            "key_results": [],
            "limitations": None,
            "future_work": None,
        }

    def to_csv(self, extractions: List[Dict[str, Any]]) -> str:
        """Format extractions as a simple CSV string."""
        import csv
        import io
        fieldnames = [
            "title", "published", "problem_statement",
            "proposed_method", "datasets_used",
            "evaluation_metrics", "key_results",
            "limitations", "future_work", "url",
        ]
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in extractions:
            # Flatten lists to semicolon-delimited strings
            flat = {k: ("; ".join(v) if isinstance(v, list) else v) for k, v in row.items()}
            writer.writerow(flat)
        return buf.getvalue()
