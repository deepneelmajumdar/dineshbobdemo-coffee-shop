"""
IBM Research Agent — Core Agent Orchestrator.
Ties together literature search, summarization, hypothesis generation,
data extraction, reference management, and report generation.
"""

import logging
import os
from typing import Dict, List, Optional

from colorama import Fore, Style, init as colorama_init

from config import IBMConfig
from data_extractor import DataExtractor
from literature_search import LiteratureSearcher, Paper
from reference_manager import ReferenceManager
from report_generator import ReportGenerator
from summarizer import PaperSummarizer

colorama_init(autoreset=True)
logger = logging.getLogger(__name__)


class ResearchAgent:
    """
    IBM Research Agent — Autonomous academic research assistant.

    Capabilities:
      • Search arXiv literature (IBM Cloud Lite — no key required)
      • Summarize papers with IBM Granite via watsonx.ai
      • Extract structured data (datasets, metrics, methods)
      • Generate novel research hypotheses
      • Draft paper sections (Introduction, Related Work, Discussion)
      • Manage and export references (BibTeX / APA / JSON)
      • Compile full Markdown/PDF research reports
    """

    def __init__(self):
        self.searcher = LiteratureSearcher()
        self.summarizer = PaperSummarizer()
        self.extractor = DataExtractor()
        self.ref_manager = ReferenceManager()
        self.reporter = ReportGenerator()
        self._papers: List[Paper] = []

        logging.basicConfig(
            level=getattr(logging, IBMConfig.LOG_LEVEL, logging.INFO),
            format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
            datefmt="%H:%M:%S",
        )

    # ------------------------------------------------------------------
    # Workflow steps (callable individually or via run_full_pipeline)
    # ------------------------------------------------------------------

    def search(self, query: str) -> List[Paper]:
        """Step 1 — Search literature on arXiv."""
        self._print_step("SEARCH", f"Query: {query}")
        papers = self.searcher.search(query)
        self._papers = papers
        self.ref_manager.add_many(papers)
        self._print_ok(f"Retrieved {len(papers)} papers.")
        return papers

    def summarize(self, papers: Optional[List[Paper]] = None) -> List[dict]:
        """Step 2 — Summarize papers with IBM Granite."""
        papers = papers or self._papers
        self._print_step("SUMMARIZE", f"Summarizing {len(papers)} papers via IBM Granite...")
        summaries = self.summarizer.summarize_papers(papers)
        self._print_ok("Summaries complete.")
        return summaries

    def extract_data(self, papers: Optional[List[Paper]] = None) -> List[dict]:
        """Step 3 — Extract structured data with IBM Granite."""
        papers = papers or self._papers
        self._print_step("EXTRACT", f"Extracting structured data from {len(papers)} papers...")
        extractions = self.extractor.extract_many(papers)
        self._print_ok("Extraction complete.")
        return extractions

    def generate_hypotheses(
        self, topic: str, papers: Optional[List[Paper]] = None
    ) -> str:
        """Step 4 — Generate novel hypotheses with IBM Granite."""
        papers = papers or self._papers
        self._print_step("HYPOTHESES", "Generating research hypotheses via IBM Granite...")
        hypotheses = self.summarizer.generate_hypotheses(topic, papers)
        self._print_ok("Hypotheses generated.")
        return hypotheses

    def draft_sections(
        self,
        research_question: str,
        sections: Optional[List[str]] = None,
        papers: Optional[List[Paper]] = None,
    ) -> Dict[str, str]:
        """Step 5 — Draft paper sections with IBM Granite."""
        papers = papers or self._papers
        sections = sections or ["Introduction", "Related Work", "Discussion"]
        drafted: Dict[str, str] = {}
        for sec in sections:
            self._print_step("DRAFT", f"Drafting '{sec}' section...")
            drafted[sec] = self.summarizer.draft_section(sec, research_question, papers)
        self._print_ok(f"Drafted {len(sections)} section(s).")
        return drafted

    def save_references(self, base_name: str = "references") -> Dict[str, str]:
        """Step 6 — Export references to disk."""
        self._print_step("REFERENCES", f"Saving {self.ref_manager.count} references...")
        paths = self.ref_manager.save(IBMConfig.OUTPUT_DIR, base_name)
        for fmt, path in paths.items():
            self._print_ok(f"  [{fmt}] → {path}")
        return paths

    def generate_report(
        self,
        topic: str,
        research_question: str,
        summaries: List[dict],
        hypotheses: str = "",
        drafted_sections: Optional[Dict[str, str]] = None,
        export_pdf: bool = False,
    ) -> Dict[str, str]:
        """Step 7 — Compile and save the full research report."""
        self._print_step("REPORT", "Generating research report...")
        md = self.reporter.generate_markdown(
            topic=topic,
            research_question=research_question,
            papers=self._papers,
            summaries=summaries,
            hypotheses=hypotheses,
            drafted_sections=drafted_sections,
            references_bib=self.ref_manager.to_bibtex(),
        )
        saved: Dict[str, str] = {}
        saved["markdown"] = self.reporter.save_markdown(md)
        if export_pdf:
            pdf_path = self.reporter.save_pdf(md)
            if pdf_path:
                saved["pdf"] = pdf_path
        self._print_ok(f"Report saved → {saved.get('markdown')}")
        return saved

    # ------------------------------------------------------------------
    # Full pipeline convenience method
    # ------------------------------------------------------------------

    def run_full_pipeline(
        self,
        query: str,
        research_question: str = "",
        draft_paper_sections: bool = True,
        export_pdf: bool = False,
    ) -> Dict:
        """
        Execute the complete research pipeline end-to-end:
          search → summarize → extract → hypotheses → draft → references → report
        """
        research_question = research_question or query
        self._print_banner(query)

        papers = self.search(query)
        if not papers:
            self._print_warn("No papers found. Try a different query.")
            return {}

        summaries = self.summarize(papers)
        extractions = self.extract_data(papers)
        hypotheses = self.generate_hypotheses(query, papers)

        drafted = {}
        if draft_paper_sections:
            drafted = self.draft_sections(research_question, papers=papers)

        ref_paths = self.save_references()

        report_paths = self.generate_report(
            topic=query,
            research_question=research_question,
            summaries=summaries,
            hypotheses=hypotheses,
            drafted_sections=drafted,
            export_pdf=export_pdf,
        )

        # Save CSV extraction data
        csv_data = self.extractor.to_csv(extractions)
        csv_path = os.path.join(IBMConfig.OUTPUT_DIR, "extracted_data.csv")
        with open(csv_path, "w", encoding="utf-8") as f:
            f.write(csv_data)

        result = {
            "papers": papers,
            "summaries": summaries,
            "extractions": extractions,
            "hypotheses": hypotheses,
            "drafted_sections": drafted,
            "references": ref_paths,
            "reports": report_paths,
            "csv": csv_path,
        }
        self._print_complete(result)
        return result

    # ------------------------------------------------------------------
    # Pretty print helpers
    # ------------------------------------------------------------------

    def _print_banner(self, topic: str) -> None:
        print(f"\n{Fore.CYAN}{'='*65}")
        print(f"  {IBMConfig.AGENT_NAME} v{IBMConfig.AGENT_VERSION}")
        print(f"  Powered by IBM Granite ({IBMConfig.MODEL_ID})")
        print(f"  Topic: {topic}")
        print(f"{'='*65}{Style.RESET_ALL}\n")

    def _print_step(self, step: str, msg: str) -> None:
        print(f"{Fore.BLUE}[{step}]{Style.RESET_ALL} {msg}")

    def _print_ok(self, msg: str) -> None:
        print(f"{Fore.GREEN}  ✔ {msg}{Style.RESET_ALL}")

    def _print_warn(self, msg: str) -> None:
        print(f"{Fore.YELLOW}  ⚠ {msg}{Style.RESET_ALL}")

    def _print_complete(self, result: dict) -> None:
        print(f"\n{Fore.CYAN}{'='*65}")
        print(f"  Pipeline Complete!")
        print(f"  Papers processed : {len(result.get('papers', []))}")
        print(f"  Report           : {result.get('reports', {}).get('markdown', 'N/A')}")
        print(f"  References       : {result.get('references', {}).get('bibtex', 'N/A')}")
        print(f"  Extracted CSV    : {result.get('csv', 'N/A')}")
        print(f"{'='*65}{Style.RESET_ALL}\n")
