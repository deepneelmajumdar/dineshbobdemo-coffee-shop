"""
IBM Research Agent — Interactive CLI entry point.
Run:  python main.py
"""

import sys
import os
import logging
from typing import Optional

from colorama import Fore, Style, init as colorama_init

colorama_init(autoreset=True)


def _banner():
    print(f"""
{Fore.CYAN}╔══════════════════════════════════════════════════════════════╗
║          IBM RESEARCH AGENT  —  Powered by IBM Granite        ║
║          IBM Cloud Lite Service: watsonx.ai                   ║
╚══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}
""")


def _prompt(msg: str, default: Optional[str] = None) -> str:
    suffix = f" [{default}]" if default else ""
    val = input(f"{Fore.YELLOW}{msg}{suffix}: {Style.RESET_ALL}").strip()
    return val if val else (default or "")


def _prompt_bool(msg: str, default: bool = False) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    val = input(f"{Fore.YELLOW}{msg} {suffix}: {Style.RESET_ALL}").strip().lower()
    if not val:
        return default
    return val in ("y", "yes", "1", "true")


def main():
    _banner()

    # Deferred import so credentials are only validated when actually needed
    try:
        from agent import ResearchAgent
        from config import IBMConfig
    except ImportError as exc:
        print(f"{Fore.RED}Import error: {exc}")
        print("Run:  pip install -r requirements.txt{Style.RESET_ALL}")
        sys.exit(1)

    print("Choose a mode:\n")
    print(f"  {Fore.GREEN}1{Style.RESET_ALL} — Full pipeline  (search → summarize → extract → hypotheses → draft → report)")
    print(f"  {Fore.GREEN}2{Style.RESET_ALL} — Search only")
    print(f"  {Fore.GREEN}3{Style.RESET_ALL} — Summarize papers")
    print(f"  {Fore.GREEN}4{Style.RESET_ALL} — Generate hypotheses")
    print(f"  {Fore.GREEN}5{Style.RESET_ALL} — Draft paper section")
    print(f"  {Fore.GREEN}6{Style.RESET_ALL} — Export references\n")

    mode = _prompt("Enter mode number", default="1")

    agent = ResearchAgent()

    if mode == "1":
        query = _prompt("Research topic / query")
        rq = _prompt("Research question (press Enter to use topic)")
        pdf = _prompt_bool("Export PDF report?", default=False)
        agent.run_full_pipeline(
            query=query,
            research_question=rq or query,
            draft_paper_sections=True,
            export_pdf=pdf,
        )

    elif mode == "2":
        query = _prompt("Search query")
        papers = agent.search(query)
        print(f"\n{Fore.CYAN}Results:{Style.RESET_ALL}")
        for i, p in enumerate(papers, 1):
            print(f"  {i}. {p.title}")
            print(f"     {Fore.GREEN}{p.url}{Style.RESET_ALL}")

    elif mode == "3":
        query = _prompt("Search query (papers will be fetched then summarized)")
        papers = agent.search(query)
        summaries = agent.summarize(papers)
        for s in summaries:
            print(f"\n{Fore.CYAN}{s['title']}{Style.RESET_ALL}")
            print(s["ai_summary"])

    elif mode == "4":
        query = _prompt("Research topic for hypothesis generation")
        papers = agent.search(query)
        hypotheses = agent.generate_hypotheses(query, papers)
        print(f"\n{Fore.CYAN}Suggested Hypotheses:{Style.RESET_ALL}\n{hypotheses}")

    elif mode == "5":
        query = _prompt("Search query")
        section = _prompt("Section to draft", default="Introduction")
        rq = _prompt("Research question")
        papers = agent.search(query)
        drafted = agent.draft_sections(rq, sections=[section], papers=papers)
        print(f"\n{Fore.CYAN}--- {section} ---{Style.RESET_ALL}\n{drafted.get(section, '')}")

    elif mode == "6":
        query = _prompt("Search query (references will be fetched and exported)")
        agent.search(query)
        agent.save_references()

    else:
        print(f"{Fore.RED}Invalid mode selected.{Style.RESET_ALL}")
        sys.exit(1)


if __name__ == "__main__":
    main()
