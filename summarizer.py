"""
IBM Research Agent — Summarizer module.
Uses IBM Granite (via watsonx.ai) to summarize abstracts and full paper contexts.
"""

import logging
from typing import List, Optional

from config import IBMConfig, get_granite_model
from literature_search import Paper

logger = logging.getLogger(__name__)


SUMMARIZE_PROMPT = """<|system|>
You are a world-class research assistant powered by IBM Granite. Your task is to
produce concise, accurate, and insightful summaries of academic paper abstracts.
Always highlight: (1) the core problem addressed, (2) the proposed approach,
(3) key findings or contributions, and (4) significance to the research field.
Keep the summary under {max_words} words.
<|user|>
Paper Title: {title}

Abstract:
{abstract}

Please provide a structured summary of this paper.
<|assistant|>
"""

HYPOTHESIS_PROMPT = """<|system|>
You are an expert research scientist powered by IBM Granite. Based on the following
collection of research papers, suggest 3–5 novel, testable research hypotheses that
represent promising directions for future investigation. Be specific, creative, and
grounded in the evidence provided.
<|user|>
Research Topic: {topic}

Papers reviewed:
{papers_text}

Suggest novel research hypotheses:
<|assistant|>
"""

DRAFT_SECTION_PROMPT = """<|system|>
You are a skilled academic writer powered by IBM Granite. Write a coherent,
well-structured {section_type} section for a research paper. Use formal academic
English, cite the provided sources, and maintain logical flow.
<|user|>
Research Question: {research_question}

Available sources:
{sources_text}

Write the {section_type} section:
<|assistant|>
"""


class PaperSummarizer:
    """
    Summarizes papers, generates hypotheses, and drafts paper sections
    using IBM Granite via watsonx.ai.
    """

    def __init__(self):
        self._model = None  # Lazy-loaded on first use

    def _get_model(self):
        if self._model is None:
            logger.info("Initialising IBM Granite model on watsonx.ai...")
            self._model = get_granite_model()
        return self._model

    def _generate(self, prompt: str) -> str:
        """Call IBM Granite and return the generated text."""
        model = self._get_model()
        response = model.generate_text(prompt=prompt)
        return response.strip() if response else ""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def summarize_paper(self, paper: Paper, max_words: Optional[int] = None) -> str:
        """
        Generate an AI summary for a single paper using IBM Granite.

        Parameters
        ----------
        paper     : Paper object with title and abstract.
        max_words : Maximum word budget for the summary.
        """
        max_words = max_words or IBMConfig.MAX_SUMMARY_LENGTH
        prompt = SUMMARIZE_PROMPT.format(
            title=paper.title,
            abstract=paper.abstract,
            max_words=max_words,
        )
        logger.info("Summarizing: %s", paper.title[:60])
        summary = self._generate(prompt)
        return summary

    def summarize_papers(self, papers: List[Paper]) -> List[dict]:
        """
        Summarize a list of papers. Returns a list of dicts with
        paper metadata + AI summary.
        """
        results = []
        for i, paper in enumerate(papers, 1):
            logger.info("[%d/%d] Summarizing paper...", i, len(papers))
            summary = self.summarize_paper(paper)
            results.append({
                "title": paper.title,
                "authors": paper.authors,
                "published": paper.published,
                "url": paper.url,
                "abstract": paper.abstract,
                "ai_summary": summary,
                "citation": paper.to_citation(),
                "citation_key": paper.citation_key,
            })
        return results

    def generate_hypotheses(self, topic: str, papers: List[Paper]) -> str:
        """
        Use IBM Granite to suggest novel research hypotheses based on
        the retrieved papers.
        """
        papers_text = "\n\n".join(
            f"[{i+1}] {p.title}\nAbstract: {p.abstract[:300]}..."
            for i, p in enumerate(papers)
        )
        prompt = HYPOTHESIS_PROMPT.format(
            topic=topic,
            papers_text=papers_text,
        )
        logger.info("Generating research hypotheses for topic: %s", topic)
        return self._generate(prompt)

    def draft_section(
        self,
        section_type: str,
        research_question: str,
        papers: List[Paper],
    ) -> str:
        """
        Draft a specified paper section (e.g. 'Introduction', 'Related Work',
        'Discussion') using IBM Granite.
        """
        sources_text = "\n".join(
            f"[{i+1}] {p.to_citation()}\n   Abstract: {p.abstract[:200]}..."
            for i, p in enumerate(papers)
        )
        prompt = DRAFT_SECTION_PROMPT.format(
            section_type=section_type,
            research_question=research_question,
            sources_text=sources_text,
        )
        logger.info("Drafting '%s' section with IBM Granite...", section_type)
        return self._generate(prompt)
