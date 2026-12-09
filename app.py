"""
IBM Research Agent — Streamlit Web Application
Run:  streamlit run app.py
"""

import io
import os
import sys
import logging
from typing import Dict, List, Optional

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Page config — must be the very first Streamlit call
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="IBM Research Agent",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Inject custom CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    /* Header bar */
    .main-header {
        background: linear-gradient(135deg, #0530ad 0%, #0062ff 100%);
        padding: 1.4rem 2rem;
        border-radius: 10px;
        margin-bottom: 1.5rem;
        color: white;
    }
    .main-header h1 { font-size: 1.8rem; margin: 0; font-weight: 700; }
    .main-header p  { font-size: 0.9rem; margin: 0.3rem 0 0; opacity: 0.85; }

    /* Step badges */
    .step-badge {
        display: inline-block;
        background: #0062ff;
        color: white;
        font-size: 0.75rem;
        font-weight: 600;
        padding: 2px 10px;
        border-radius: 12px;
        margin-bottom: 6px;
    }

    /* Paper card */
    .paper-card {
        border: 1px solid #e0e0e0;
        border-left: 4px solid #0062ff;
        border-radius: 8px;
        padding: 1rem 1.2rem;
        margin-bottom: 1rem;
        background: #fafafa;
    }
    .paper-card h4 { margin: 0 0 4px; font-size: 1rem; color: #161616; }
    .paper-card .meta { font-size: 0.8rem; color: #525252; margin-bottom: 6px; }

    /* Hypothesis block */
    .hypo-block {
        background: #edf5ff;
        border-left: 4px solid #0062ff;
        border-radius: 6px;
        padding: 1rem 1.2rem;
        margin-bottom: 1rem;
        white-space: pre-wrap;
        font-size: 0.92rem;
    }

    /* Status pill */
    .status-ok   { color: #24a148; font-weight: 600; }
    .status-warn { color: #f1620b; font-weight: 600; }

    /* Footer */
    .footer {
        text-align: center;
        font-size: 0.78rem;
        color: #8d8d8d;
        margin-top: 3rem;
        padding-top: 1rem;
        border-top: 1px solid #e0e0e0;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _check_credentials() -> bool:
    """Return True if the active provider's credentials look real."""
    provider = os.getenv("LLM_PROVIDER", "replicate")
    if provider == "replicate":
        token = os.getenv("REPLICATE_API_TOKEN", "")
        return bool(token and not token.startswith("your_"))
    # watsonx fallback
    api_key = os.getenv("IBM_WATSONX_API_KEY", "")
    proj_id = os.getenv("IBM_WATSONX_PROJECT_ID", "")
    return bool(api_key and proj_id and
                not api_key.startswith("your_") and
                not proj_id.startswith("your_"))


@st.cache_resource(show_spinner=False)
def _get_agent():
    """Cached ResearchAgent instance (one per Streamlit session worker)."""
    from agent import ResearchAgent
    return ResearchAgent()


def _session(key: str, default=None):
    if key not in st.session_state:
        st.session_state[key] = default
    return st.session_state[key]


# ---------------------------------------------------------------------------
# Sidebar — Configuration
# ---------------------------------------------------------------------------

with st.sidebar:
    st.image(
        "https://upload.wikimedia.org/wikipedia/commons/5/51/IBM_logo.svg",
        width=80,
    )
    st.markdown("## ⚙️ Configuration")

    provider = os.getenv("LLM_PROVIDER", "replicate")
    creds_ok = _check_credentials()

    if creds_ok:
        st.success(f"Credentials loaded ✔")
    else:
        st.error("Credentials missing / placeholder")
        if provider == "replicate":
            st.info("Edit **.env** and set:\n- `REPLICATE_API_TOKEN`\n\nGet one at https://replicate.com/account/api-tokens")
        else:
            st.info("Edit **.env** and set:\n- `IBM_WATSONX_API_KEY`\n- `IBM_WATSONX_PROJECT_ID`")

    st.markdown("---")
    st.markdown("**Provider**")
    st.code(provider.upper(), language=None)

    st.markdown("**Model**")
    model_id = os.getenv("GRANITE_MODEL_ID", "ibm-granite/granite-4.2-8b")
    st.code(model_id, language=None)

    if provider == "replicate":
        st.markdown("**Replicate API**")
        st.code("replicate.com", language=None)
    else:
        st.markdown("**Endpoint**")
        st.code(os.getenv("IBM_WATSONX_URL", "https://us-south.ml.cloud.ibm.com"), language=None)

    st.markdown("---")
    max_papers = st.slider("Max papers to retrieve", 3, 20,
                           int(os.getenv("MAX_PAPERS_PER_QUERY", 10)))
    export_pdf = st.checkbox("Generate PDF report", value=False)

    st.markdown("---")
    st.markdown("**Pipeline Steps**")
    do_summarize  = st.checkbox("Summarize papers",        value=True)
    do_extract    = st.checkbox("Extract structured data", value=True)
    do_hypotheses = st.checkbox("Generate hypotheses",     value=True)
    do_draft      = st.checkbox("Draft paper sections",    value=True)

    sections_map = {
        "Introduction":  st.checkbox("→ Introduction",   value=True),
        "Related Work":  st.checkbox("→ Related Work",   value=True),
        "Discussion":    st.checkbox("→ Discussion",      value=True),
    }
    sections_to_draft = [s for s, v in sections_map.items() if v]


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.markdown("""
<div class="main-header">
  <h1>🔬 IBM Research Agent</h1>
  <p>Autonomous academic research assistant · Powered by <strong>IBM Granite</strong>
     via <strong>IBM Cloud Lite — watsonx.ai</strong></p>
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Input section
# ---------------------------------------------------------------------------

col_q, col_rq = st.columns([1, 1])
with col_q:
    query = st.text_input(
        "🔍 Research Topic / Query",
        placeholder="e.g. large language models for drug discovery",
        key="query_input",
    )
with col_rq:
    research_question = st.text_input(
        "❓ Research Question (optional)",
        placeholder="e.g. How can LLMs accelerate lead compound identification?",
        key="rq_input",
    )

run_btn = st.button("🚀 Run Research Pipeline", type="primary",
                    disabled=not (query and creds_ok))

if not creds_ok:
    st.warning("⚠️ Configure IBM Cloud credentials in `.env` to enable the pipeline.")

if query and not creds_ok:
    st.info("You can still preview the UI — results will appear once credentials are set.")


# ---------------------------------------------------------------------------
# Pipeline execution
# ---------------------------------------------------------------------------

if run_btn and query and creds_ok:
    rq = research_question.strip() or query

    # Reset state
    for k in ["papers", "summaries", "extractions", "hypotheses",
              "drafted", "ref_paths", "report_paths", "csv_data"]:
        st.session_state[k] = None

    agent = _get_agent()
    # Apply sidebar max_papers to searcher
    agent.searcher.max_results = max_papers

    progress = st.progress(0, text="Starting pipeline…")
    status   = st.empty()

    try:
        # Step 1 — Search
        status.info("🔎 Step 1/7 — Searching arXiv literature…")
        papers = agent.search(query)
        st.session_state["papers"] = papers
        progress.progress(14, text=f"Found {len(papers)} papers")

        if not papers:
            st.warning("No papers found. Try a broader query.")
            st.stop()

        # Step 2 — Summarize
        summaries = []
        if do_summarize:
            status.info("🤖 Step 2/7 — Summarizing with IBM Granite…")
            summaries = agent.summarize(papers)
            st.session_state["summaries"] = summaries
        progress.progress(28, text="Summaries complete")

        # Step 3 — Extract
        extractions = []
        if do_extract:
            status.info("📊 Step 3/7 — Extracting structured data with IBM Granite…")
            extractions = agent.extract_data(papers)
            st.session_state["extractions"] = extractions
        progress.progress(42, text="Extraction complete")

        # Step 4 — Hypotheses
        hypotheses = ""
        if do_hypotheses:
            status.info("💡 Step 4/7 — Generating research hypotheses with IBM Granite…")
            hypotheses = agent.generate_hypotheses(query, papers)
            st.session_state["hypotheses"] = hypotheses
        progress.progress(57, text="Hypotheses generated")

        # Step 5 — Draft sections
        drafted: Dict[str, str] = {}
        if do_draft and sections_to_draft:
            status.info(f"✍️ Step 5/7 — Drafting sections: {', '.join(sections_to_draft)}…")
            drafted = agent.draft_sections(rq, sections=sections_to_draft, papers=papers)
            st.session_state["drafted"] = drafted
        progress.progress(71, text="Sections drafted")

        # Step 6 — References
        status.info("📚 Step 6/7 — Exporting references…")
        ref_paths = agent.save_references()
        st.session_state["ref_paths"] = ref_paths
        progress.progress(85, text="References saved")

        # Step 7 — Report
        status.info("📄 Step 7/7 — Generating research report…")
        report_paths = agent.generate_report(
            topic=query,
            research_question=rq,
            summaries=summaries,
            hypotheses=hypotheses,
            drafted_sections=drafted,
            export_pdf=export_pdf,
        )
        st.session_state["report_paths"] = report_paths

        # CSV
        csv_data = agent.extractor.to_csv(extractions) if extractions else ""
        st.session_state["csv_data"] = csv_data

        progress.progress(100, text="Pipeline complete ✔")
        status.success("✅ Research pipeline completed successfully!")

    except EnvironmentError as exc:
        progress.empty()
        status.error(f"🔒 Credential error: {exc}")
    except Exception as exc:
        progress.empty()
        status.error(f"❌ Pipeline error: {exc}")
        st.exception(exc)


# ---------------------------------------------------------------------------
# Results tabs
# ---------------------------------------------------------------------------

papers      = st.session_state.get("papers")
summaries   = st.session_state.get("summaries")
extractions = st.session_state.get("extractions")
hypotheses  = st.session_state.get("hypotheses")
drafted     = st.session_state.get("drafted")
ref_paths   = st.session_state.get("ref_paths")
report_paths = st.session_state.get("report_paths")
csv_data    = st.session_state.get("csv_data")

if papers:
    tab_papers, tab_summaries, tab_extract, tab_hypo, tab_draft, tab_refs, tab_report = st.tabs([
        f"📄 Papers ({len(papers)})",
        "🤖 Summaries",
        "📊 Data Extraction",
        "💡 Hypotheses",
        "✍️ Drafted Sections",
        "📚 References",
        "📋 Report",
    ])

    # ---- Tab 1: Papers ----
    with tab_papers:
        st.markdown(f"### {len(papers)} papers retrieved from arXiv")
        for i, p in enumerate(papers, 1):
            with st.expander(f"[{i}] {p.title}", expanded=(i == 1)):
                c1, c2 = st.columns([2, 1])
                with c1:
                    authors_str = ", ".join(p.authors[:4])
                    if len(p.authors) > 4:
                        authors_str += " et al."
                    st.markdown(f"**Authors:** {authors_str}")
                    st.markdown(f"**Published:** {p.published} &nbsp;|&nbsp; **Source:** {p.source}")
                    if p.categories:
                        st.markdown(f"**Categories:** `{'`, `'.join(p.categories[:4])}`")
                with c2:
                    st.markdown(f"[🔗 View on arXiv]({p.url})")
                    st.markdown(f"[📥 PDF]({p.pdf_url})")
                st.markdown("**Abstract:**")
                st.write(p.abstract)

    # ---- Tab 2: Summaries ----
    with tab_summaries:
        if summaries:
            st.markdown("### IBM Granite — Paper Summaries")
            for s in summaries:
                with st.expander(s["title"], expanded=False):
                    st.markdown(f"**Citation key:** `{s['citation_key']}`")
                    st.markdown(f"**Published:** {s['published']}")
                    st.markdown("**AI Summary (IBM Granite):**")
                    st.info(s["ai_summary"])
                    st.markdown(f"**Citation:** {s['citation']}")
        else:
            st.info("Summarization was not run. Enable it in the sidebar.")

    # ---- Tab 3: Data Extraction ----
    with tab_extract:
        if extractions:
            st.markdown("### IBM Granite — Structured Data Extraction")
            import pandas as pd
            rows = []
            for e in extractions:
                rows.append({
                    "Title": e.get("title", "")[:60],
                    "Published": e.get("published", ""),
                    "Problem": e.get("problem_statement") or "—",
                    "Method": e.get("proposed_method") or "—",
                    "Datasets": "; ".join(e.get("datasets_used") or []) or "—",
                    "Metrics": "; ".join(e.get("evaluation_metrics") or []) or "—",
                })
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True)

            if csv_data:
                st.download_button(
                    "⬇️ Download Extraction CSV",
                    data=csv_data,
                    file_name="extracted_data.csv",
                    mime="text/csv",
                )

            st.markdown("#### Raw JSON per paper")
            for e in extractions:
                with st.expander(e.get("title", "")[:80]):
                    st.json({k: v for k, v in e.items() if k != "title"})
        else:
            st.info("Data extraction was not run. Enable it in the sidebar.")

    # ---- Tab 4: Hypotheses ----
    with tab_hypo:
        if hypotheses:
            st.markdown("### IBM Granite — Research Hypotheses")
            st.markdown(
                f'<div class="hypo-block">{hypotheses}</div>',
                unsafe_allow_html=True,
            )
            st.download_button(
                "⬇️ Download Hypotheses",
                data=hypotheses,
                file_name="hypotheses.txt",
                mime="text/plain",
            )
        else:
            st.info("Hypothesis generation was not run. Enable it in the sidebar.")

    # ---- Tab 5: Drafted Sections ----
    with tab_draft:
        if drafted:
            st.markdown("### IBM Granite — Drafted Paper Sections")
            for section, content in drafted.items():
                st.markdown(f"#### {section}")
                st.text_area(section, value=content, height=250, key=f"draft_{section}")
        else:
            st.info("Section drafting was not run. Enable sections in the sidebar.")

    # ---- Tab 6: References ----
    with tab_refs:
        st.markdown("### Reference Library")
        if ref_paths:
            rcol1, rcol2, rcol3 = st.columns(3)

            bib_path = ref_paths.get("bibtex", "")
            apa_path = ref_paths.get("apa", "")
            json_path = ref_paths.get("json", "")

            if bib_path and os.path.exists(bib_path):
                with open(bib_path, encoding="utf-8") as f:
                    bib_text = f.read()
                with rcol1:
                    st.download_button("⬇️ BibTeX (.bib)", data=bib_text,
                                       file_name="references.bib", mime="text/plain")
                st.markdown("**BibTeX Preview:**")
                st.code(bib_text[:2000] + ("…" if len(bib_text) > 2000 else ""),
                        language="bibtex")

            if apa_path and os.path.exists(apa_path):
                with open(apa_path, encoding="utf-8") as f:
                    apa_text = f.read()
                with rcol2:
                    st.download_button("⬇️ APA (.txt)", data=apa_text,
                                       file_name="references_apa.txt", mime="text/plain")

            if json_path and os.path.exists(json_path):
                with open(json_path, encoding="utf-8") as f:
                    json_text = f.read()
                with rcol3:
                    st.download_button("⬇️ JSON", data=json_text,
                                       file_name="references.json", mime="application/json")
        else:
            st.info("No references saved yet.")

    # ---- Tab 7: Report ----
    with tab_report:
        st.markdown("### Research Report")
        if report_paths:
            md_path = report_paths.get("markdown", "")
            if md_path and os.path.exists(md_path):
                with open(md_path, encoding="utf-8") as f:
                    md_text = f.read()
                st.download_button(
                    "⬇️ Download Markdown Report",
                    data=md_text,
                    file_name="research_report.md",
                    mime="text/markdown",
                )
                with st.expander("Preview Report", expanded=True):
                    st.markdown(md_text)

            pdf_path = report_paths.get("pdf", "")
            if pdf_path and os.path.exists(pdf_path):
                with open(pdf_path, "rb") as f:
                    pdf_bytes = f.read()
                st.download_button(
                    "⬇️ Download PDF Report",
                    data=pdf_bytes,
                    file_name="research_report.pdf",
                    mime="application/pdf",
                )
        else:
            st.info("Report has not been generated yet.")

else:
    # Empty state
    st.markdown("---")
    st.markdown("""
    ### How to use
    1. **Configure** IBM Cloud credentials in your `.env` file
    2. **Enter** a research topic or query above
    3. **Select** pipeline steps in the sidebar
    4. **Click** "Run Research Pipeline"

    The agent will search arXiv, summarize papers with **IBM Granite**, extract data,
    generate hypotheses, draft paper sections, and compile a full report — all automatically.
    """)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("#### 📚 Literature Search\nFetches relevant papers from arXiv using public API")
    with c2:
        st.markdown("#### 🤖 IBM Granite AI\nSummarizes, extracts, drafts, and generates hypotheses")
    with c3:
        st.markdown("#### 📄 Reports & References\nExports BibTeX, APA, JSON and full Markdown/PDF reports")


# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.markdown(
    '<div class="footer">IBM Research Agent v1.0.0 · '
    'Powered by IBM Granite on watsonx.ai (IBM Cloud Lite) · '
    'Built with Streamlit</div>',
    unsafe_allow_html=True,
)
