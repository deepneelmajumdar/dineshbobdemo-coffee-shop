# IBM Research Agent

An autonomous AI-powered research assistant that uses **IBM Granite** (via **IBM Cloud Lite — watsonx.ai**) to accelerate academic and scientific R&D.

---

## 🚀 Features

| Capability | Description |
|---|---|
| 📚 Literature Search | Fetches papers from arXiv using the public API |
| 🤖 AI Summarization | IBM Granite summarizes abstracts into structured insights |
| 🔬 Data Extraction | Extracts methods, datasets, metrics, and results as JSON/CSV |
| 💡 Hypothesis Generation | Granite suggests novel, testable research directions |
| ✍️ Paper Section Drafting | Drafts Introduction, Related Work, Discussion sections |
| 📑 Reference Management | Exports BibTeX, APA, IEEE, and JSON citation libraries |
| 📊 Report Generation | Compiles full Markdown (+ optional PDF) research reports |

---

## 🏗 Architecture

```
research agent/
├── main.py               ← Interactive CLI entry point
├── agent.py              ← Orchestrator — full pipeline & individual steps
├── config.py             ← IBM watsonx.ai / Granite credentials & client
├── literature_search.py  ← arXiv search, Paper dataclass
├── summarizer.py         ← IBM Granite: summarize, hypotheses, draft sections
├── data_extractor.py     ← IBM Granite: structured JSON/CSV extraction
├── reference_manager.py  ← BibTeX / APA / IEEE / JSON reference export
├── report_generator.py   ← Markdown + PDF report compilation
├── requirements.txt      ← Python dependencies
├── .env                  ← Your IBM Cloud credentials (never commit!)
└── outputs/              ← Generated reports, references, CSVs
```

---

## ☁️ IBM Cloud Lite Services Used

| Service | Purpose |
|---|---|
| **IBM watsonx.ai** (Lite) | Hosts IBM Granite LLM inference |
| **IBM Granite 3 8B Instruct** | NLP backbone for summarization, extraction, drafting |

**No IBM Cloud Lite cost** — the watsonx.ai Lite plan includes free token allowances sufficient for research workloads.

---

## ⚙️ Setup

### 1. Clone & install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure IBM Cloud credentials

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable | Where to find it |
|---|---|
| `IBM_WATSONX_API_KEY` | [IBM Cloud → Manage → API Keys](https://cloud.ibm.com/iam/apikeys) |
| `IBM_WATSONX_PROJECT_ID` | [watsonx.ai → Projects → your project → Manage → General](https://dataplatform.cloud.ibm.com) |
| `IBM_WATSONX_URL` | Region endpoint (default: `https://us-south.ml.cloud.ibm.com`) |
| `GRANITE_MODEL_ID` | `ibm/granite-3-8b-instruct` (Lite-compatible) |

### 3. Run the agent

```bash
python main.py
```

---

## 🔄 Usage — Full Pipeline Example

```python
from agent import ResearchAgent

agent = ResearchAgent()
result = agent.run_full_pipeline(
    query="large language models for protein structure prediction",
    research_question="How can LLMs improve de novo protein folding accuracy?",
    draft_paper_sections=True,
    export_pdf=False,
)
# result["reports"]["markdown"]  → path to generated report
# result["references"]["bibtex"] → path to .bib file
# result["csv"]                  → path to extracted data CSV
```

---

## 🔧 Individual Step API

```python
agent = ResearchAgent()

# 1. Search
papers = agent.search("quantum computing error correction")

# 2. Summarize
summaries = agent.summarize(papers)

# 3. Extract structured data
extractions = agent.extract_data(papers)

# 4. Generate hypotheses
hypotheses = agent.generate_hypotheses("quantum error correction", papers)

# 5. Draft a section
sections = agent.draft_sections(
    "How can surface codes be optimised for NISQ devices?",
    sections=["Introduction", "Related Work"],
    papers=papers,
)

# 6. Export references
agent.save_references(base_name="quantum_refs")

# 7. Generate report
agent.generate_report(
    topic="Quantum Error Correction",
    research_question="...",
    summaries=summaries,
    hypotheses=hypotheses,
    drafted_sections=sections,
)
```

---

## 🌐 Granite Model Options (IBM Cloud Lite)

| Model ID | Best for |
|---|---|
| `ibm/granite-3-8b-instruct` | General research tasks (default) |
| `ibm/granite-13b-instruct-v2` | Longer documents, complex reasoning |
| `ibm/granite-20b-multilingual` | Non-English research papers |

Change the model in `.env`:
```
GRANITE_MODEL_ID=ibm/granite-13b-instruct-v2
```

---

## 📂 Output Files

After a full pipeline run, the `outputs/` directory will contain:

```
outputs/
├── research_report_<timestamp>.md   ← Full Markdown research report
├── research_report_<timestamp>.pdf  ← PDF version (if reportlab installed)
├── references.bib                   ← BibTeX citations
├── references_apa.txt               ← APA reference list
├── references.json                  ← JSON citation database
└── extracted_data.csv               ← Structured extraction CSV
```

---

## 🔒 Security

- **Never commit `.env`** — it is listed in `.gitignore`
- Use IBM Cloud IAM fine-grained API keys scoped to watsonx.ai only
- Rotate keys regularly via [IBM Cloud IAM](https://cloud.ibm.com/iam/apikeys)

---

## 📋 Requirements

- Python 3.9+
- IBM Cloud account (free Lite tier is sufficient)
- watsonx.ai project created at [dataplatform.cloud.ibm.com](https://dataplatform.cloud.ibm.com)
