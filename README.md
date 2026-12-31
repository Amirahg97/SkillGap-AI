# SkillGap AI 2.0 | Multi-Agent Career Analysis

[![SkillGap CI](https://github.com/Amirahg97/SkillGap-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Amirahg97/SkillGap-AI/actions/workflows/ci.yml)

> **Team project · Personal engineering fork.** This repository preserves the original team's work from [mnarzaid247-stack/SkillGap-AI](https://github.com/mnarzaid247-stack/SkillGap-AI).

## Amirah Alharbi — contribution

- Developed the Requirements Agent for structured extraction of mandatory, preferred, and supporting job requirements.
- Developed the Gap Analyzer for deterministic skill comparison, evidence-gap detection, and required-skill coverage.
- Original contribution: [Add requirements and gap analyzer agents](https://github.com/Amirahg97/SkillGap-AI/commit/f198165b3b2c27accb9961a522c8a89046f29859).
- This personal fork includes additional robustness tests, bilingual terminology matching, evidence-aware coverage, source-grounded proposals, concept-vector retrieval, a deterministic learning roadmap, session safeguards, and reproducible synthetic benchmarks. The original team repository is unchanged.

**بالعربية:** مشروع جماعي لتحليل الفجوة المهارية بين السيرة الذاتية ومتطلبات الوظيفة. مساهمتي الأساسية هي وكيل استخراج المتطلبات ووكيل تحليل الفجوات، مع نسخة شخصية تعرض التطوير والاختبارات.

**SkillGap AI** is a multi-agent career analysis system that compares a candidate's CV with real job opportunities, identifies source-supported skill gaps, and generates a practical development plan.

The system uses **LangGraph** to orchestrate multiple specialized agents, **OpenRouter** for LLM access, **Tavily** for live job discovery, and **FastAPI** to expose the workflow through a simple web interface.

---

## Overview

SkillGap AI helps a user answer three practical questions:

1. **Which current jobs are relevant to my target role and location?**
2. **Which required skills do I already have, and which ones are missing?**
3. **What should I learn or build next to improve my chances?**

The user uploads a PDF CV, enters a target role and location, reviews real job opportunities found by the system, selects one job, and receives a grounded skill-gap analysis and career development plan.

---

## What's new in 2.0

- **Bilingual concept embeddings:** curated topics for 35 canonical technologies, IDF weighting and cosine similarity. Arabic and English aliases share the same vector. Unknown topics abstain; related terms are never treated as equivalent. This is a small, transparent concept-vector prototype, **not** a pretrained neural embedding model or a vector database.
- **Practical roadmap:** missing mandatory skills, unsupported listed skills and preferred gaps become ordered bilingual exercises with concrete deliverables. No invented deadlines or proficiency scores.
- **Supervisor integrity gate:** recompute the structured report independently of the LLM before allowing the final report. The gate checks the deterministic content, not every free-text model claim.
- **Local API privacy:** explicit external-processing consent, bounded PDF reads (10 MiB, 20 pages, 20,000 extracted characters), no-store response headers, single-process opaque bearer session IDs, 32 concurrent/resumable sessions, and 15-minute idle expiry. Checkpoints are removed on completion/failure or during subsequent session operations after expiry. IDs are not authentication; do not expose this local API publicly without authentication, request limits, isolation, TLS and an operational retention policy. PDF parsing is not sandboxed. Provider retention is outside this application's control.
- **Public demo:** [SkillGap AI interactive demo](https://skillgap-ai-demo.onrender.com/) uses only synthetic profiles; the static assets are generated from the Python analyzer. No uploading real CVs or external calls in this deployment. Public demo changes require deployment of this branch after review.
- **Evaluation:** `python -m examples.evaluate_matching`, `python -m examples.evaluate_grounding`, and `python -m examples.evaluate_retrieval`. All benchmarks are small and authored for regression, not independent real-world metrics or hiring assessments. Live provider quality, production security, and actual job-market accuracy are not established by these tests.

## Key Features

- PDF CV upload and text extraction
- Structured candidate profile analysis
- Live job search using Tavily
- Parallel execution of profile analysis and job discovery
- Job-result validation and search refinement
- Human-in-the-Loop job selection
- Job requirement extraction
- Deterministic skill-gap comparison
- Skill coverage calculation
- Evidence-gap detection for skills listed without clear supporting experience
- Prioritized learning recommendations
- Portfolio project recommendation
- Supervisor-based validation and retry logic
- Controlled failure handling
- LangGraph checkpointing for interrupted/resumed workflows
- FastAPI backend with a lightweight web frontend

---

## Multi-Agent Architecture

The system is composed of specialized agents, each responsible for a specific stage of the workflow.

| Component | Responsibility |
|---|---|
| **Profile Analyzer** | Extracts skills, projects, experience, education, skill evidence, and estimated experience level from the CV. |
| **Job Scout** | Searches for current job opportunities matching the target role and location using Tavily. |
| **Requirements Agent** | Extracts required skills, preferred skills, tools, frameworks, and other structured requirements from the selected job. |
| **Gap Analyzer** | Deterministically compares verified candidate skills with job requirements and calculates skill coverage. |
| **Career Coach** | Converts verified gaps into prioritized learning steps, a portfolio project, and an application recommendation. |
| **Supervisor** | Reviews selected agent outputs and decides whether to approve, retry, or stop with a controlled failure. |

---

## Workflow

```mermaid
flowchart TD
    A[Upload CV + Target Role + Location] --> B[Input Guard]
    B --> C[Parallel Start]

    C --> D[Profile Analyzer]
    C --> E[Job Scout]

    D --> F[Supervisor Review]
    F -->|Approved| G[Profile Ready]
    F -->|Retry| D

    E --> H[Job Validation]
    H -->|Enough Results| I[Jobs Ready]
    H -->|Limited Results| I
    H -->|Retry Search| E

    G --> J[Human-in-the-Loop Job Selection]
    I --> J

    J --> K[Selected Job Enrichment]
    K --> L[Requirements Agent]
    L --> M[Supervisor Review]
    M -->|Approved| N[Gap Analyzer]
    M -->|Retry| L

    N --> R[Concept retrieval and learning roadmap]
    R --> O[Career Coach]
    O --> P[Supervisor Review]
    P -->|Approved after deterministic report check| Q[Final Report]
    P -->|Retry| O

    B -->|Invalid Input| X[Controlled Failure]
    H -->|Failure| X
    F -->|Failure| X
    M -->|Failure| X
    P -->|Failure| X
```

### Parallel Execution

After input validation, the workflow fans out into two independent branches:

- **Profile Analyzer** analyzes the CV.
- **Job Scout** searches for relevant job opportunities.

LangGraph then waits for both branches to become ready before continuing to the Human-in-the-Loop job selection step.

---

## Human-in-the-Loop

SkillGap AI does not automatically choose a job for the user.

After the first stage completes, the LangGraph execution is paused using `interrupt()`. The frontend displays the available jobs, and the user chooses the opportunity they want to analyze.

The same workflow is then resumed using the stored `thread_id`, preserving the graph state through LangGraph checkpointing.

---

## Skill Gap Analysis

The Gap Analyzer uses deterministic comparison rather than asking an LLM to invent a match score.

It:

- normalizes skill names and common aliases
- removes duplicate skills
- identifies matching required skills
- identifies missing required skills
- separates preferred-skill matches
- detects skills that appear in the CV but have no clear supporting evidence
- calculates required-skill coverage

This keeps the final recommendations grounded in data extracted from the CV and the selected job.

---

## Tech Stack

### Backend and Orchestration

- Python
- FastAPI
- LangGraph
- LangChain
- Pydantic
- Uvicorn

### AI and Search

- OpenRouter
- OpenAI-compatible `ChatOpenAI`
- Tavily Search API

### File Processing

- PyPDF

### Frontend

- HTML
- CSS
- JavaScript

---

## Project Structure

```text
SkillGap-AI/
├── agents/
│   ├── __init__.py
│   ├── career_coach.py
│   ├── gap_analyzer.py
│   ├── job_scout.py
│   ├── profile_analyzer.py
│   ├── requirements_agent.py
│   └── supervisor.py
│
├── examples/offline_demo.py
├── tests/
├── .github/workflows/ci.yml
├── frontend/
│   └── index.html
│
├── .env.example
├── .gitignore
├── api.py
├── requirements.txt
├── skillgap_ai.py
└── README.md
```

---

## Environment Variables

Create a `.env` file in the project root:

```env
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=your_openrouter_model
TAVILY_API_KEY=your_tavily_api_key
```

You can copy the provided example file:

### macOS / Linux

```bash
cp .env.example .env
```

### Windows PowerShell

```powershell
Copy-Item .env.example .env
```

Then add your API keys and preferred OpenRouter model.

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Amirahg97/SkillGap-AI.git
cd SkillGap-AI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create `.env` from `.env.example` and fill in:

- `OPENROUTER_API_KEY`
- `OPENROUTER_MODEL`
- `TAVILY_API_KEY`

---

## Interactive Portfolio Demo

A dependency-free, bilingual Arabic/English browser dashboard supports right-to-left and left-to-right layouts and shows twelve fictional candidate/role combinations. Arabic is the default; use the language controls to switch without resetting the selected profile or role. The data is generated by the Python Gap Analyzer, not calculated or fabricated in the browser. Select a candidate and role to explore required-skill coverage, matched and missing skills, evidence gaps, preferred skills, and priorities. The new bilingual profile demonstrates Arabic skill labels matching English requirements, with per-skill explanations and a separate evidence-present coverage measure. No real CVs, live AI services, API credentials, or accounts are used.

To run locally from the root of this fork:

```bash
python -m http.server 8080 --directory portfolio_demo
```

Open `http://localhost:8080`. To regenerate the data after changes to the algorithm:

```bash
python -m examples.build_portfolio_demo
python -m examples.build_portfolio_demo --check
```

The full multi-agent application remains separate from this intentionally offline demonstration.

---

## SkillGap AI 2.0 — Phase 1: explainable bilingual matching

The existing Requirements Agent and Gap Analyzer share a versioned
[English–Arabic skill taxonomy](agents/skill_taxonomy.py). It normalizes
Unicode, Arabic diacritics and tatweel, and explicitly curated equivalent
names. Unrecognized names remain literal; it does not infer equivalence
from substring similarity, a related technology, or a broader concept.

```mermaid
flowchart LR
    A[Structured CV skills] --> C[Canonical skill IDs]
    B[Required and preferred job skills] --> C
    C --> D[Deduplicate and match]
    D --> E[Listed skill coverage]
    D --> F[Evidence-present coverage]
    D --> G[Per-requirement trace]
```

- **Listed skill coverage:** matched unique required skills / all unique
  required skills. Preferred skills do not inflate the denominator.
- **Evidence-present coverage:** matched required skills with a described
  evidence item / all unique required skills. A bare evidence-map key for
  an unlisted skill does not create a match.
- **Explainability:** each requirement includes its original candidate
  label, canonical concept, category, match method (exact, equivalent
  name, or none), and evidence status. Existing output fields are retained.
- **Conservative limits:** GitHub is not treated as Git, PostgreSQL is
  not automatically SQL, and related AI concepts remain distinct. This is
  terminology normalization, not embedding-based semantic search.

### Reproducible matching evaluation

Run `python -m examples.evaluate_matching`. The same generated report
is displayed in the bilingual sample dashboard.

| Synthetic skill-name benchmark (40 pairs) | Normalized exact-name baseline | Bilingual taxonomy |
|---|---:|---:|
| Equivalent pairs found (out of 20) | 4 | 18 |
| Recall | 20% | 90% |
| Precision | 100% | 100% |
| F1 | 33.33% | 94.74% |
| False equivalents (out of 20 distinct pairs) | 0 | 0 |

This is a small authored **regression benchmark**, not a held-out test on
real CVs. The 2 missed equivalent phrases are included in the report.
The perfect precision on these 20 negative pairs is not a production
guarantee. This benchmark does not evaluate NLP extraction, live LLMs,
proficiency, hiring likelihood, demographic fairness, or candidate
selection. The project is intended for self-guided learning, not
automated hiring decisions.

### Phase 2: source-grounded skill extraction

Both LLM extraction agents now pass their proposed technical skills through
a shared, local [source-span validator](agents/source_grounding.py) before
the Gap Analyzer calculates coverage. The original LangGraph workflow and
structured JSON fields remain usable.

```mermaid
flowchart TD
    CV[CV text] --> P[Profile Analyzer proposals]
    JD[Job advertisement] --> R[Requirements Agent proposals]
    P --> V[Local source-span validation]
    R --> V
    CV --> V
    JD --> V
    V --> A[Accepted skill mentions and source spans]
    V --> X[Excluded ambiguous or unsupported proposals]
    A --> G[Deterministic Gap Analyzer]
```

- A candidate skill requires a positive name or recognized equivalent in
  the original CV. A bare skill list is counted as listed only; the validator
  replaces model-written evidence with an exact source clause containing an
  explicit action cue. It is a described claim, not proof of competence.
- Job skills need an explicit required/preferred cue in their clause or a
  recognized preceding list heading. The source overrides a model's proposed
  category; conflicts, alternatives, and ambiguous categories abstain.
- `skill_sources` and `requirement_sources` are keyed by canonical skill;
  their `quote`, `start`, and `end` preserve the original trimmed document
  (Python Unicode code-point offsets). Inherited categories include a separate
  `category_source` span. `grounding_summary` counts proposed, accepted,
  and excluded skills; `gap_analysis.source_grounding` surfaces those counts.
- Skill matching uses boundary-aware token phrases to avoid matching Git
  inside GitHub or SQL inside PostgreSQL. Common negation, third-party
  experience, and instruction-like clauses are excluded. The live agents
  return a controlled failure when no candidate skills or mandatory
  requirements can be grounded. Job text longer than 30,000 characters is
  rejected before the provider call.

**Evaluation:** `python -m examples.evaluate_grounding` reproduces 11
authored synthetic source cases covering 35 proposed skill statuses.
33/35 statuses match the labels; all 24 emitted source/heading spans round
trip to the exact original text; no expected-excluded proposal was accepted
in this small suite. Two misses are reported: an out-of-lexicon action phrase
and an attached Arabic conjunction. The bilingual static demo includes the
actual validator output, not a simulated LLM response.

**Limits:** this is a rule-based NLP validation layer over model proposals,
not a trained NER model or benchmark of live model extraction recall. A
model may omit a genuine skill. Rules cannot resolve every negation,
alternative, indirect phrase, nested section, or malicious instruction.
Only the proposed technical-skill lists and associated coverage are checked;
other model-generated fields (summary, education, experience, responsibilities)
still rely on the existing structured extraction/supervisor. Source evidence
can include sensitive CV text in the local application; it is not logged by
this validator and no real CV is included in the public demo. The original
live application still sends CV text to its configured provider and is not
production-ready for sensitive data or automated hiring.

### Next phases

1. Explore optional embedding retrieval for suggestions, with an explicit
   human review boundary; never silently elevate a similarity into a match.
2. Improve learning-plan evidence, privacy, session boundaries, and
   integration testing of the full graph.

---

## Offline Demo and Tests

The following example uses only synthetic data and the deterministic Gap Analyzer. No API key, CV upload, network calls, or paid model access is needed.

```bash
python -m examples.offline_demo
```

Expected result:

| Measure | Result |
|---|---|
| Required skills | Python, ML, SQL |
| Matching required skills | Python, ML |
| Missing required skill | SQL |
| Required skill coverage | 66.7% (2 of 3) |
| Matching skill without evidence | ML |
| Evidence-present coverage | 33.3% (1 of 3) |
| Missing preferred skill | Docker |

Coverage measures **skills listed in the candidate profile**, not verified proficiency or hiring probability. Evidence gaps are reported separately. Evidence-present coverage uses the same required-skills denominator and counts only matched skills with nonempty evidence descriptions extracted from the CV; it is not independent verification of those descriptions. Duplicate aliases count once; mandatory skills take precedence over preferred skills.

Run the regression tests after installing dependencies:

```bash
python -m unittest discover -s tests -v
```

The tests use a fake LLM response and synthetic inputs. They cover malformed payloads, duplicate skills, aliases, evidence gaps, required vs. preferred skills, structured extraction and JSON fallback, controlled error handling, the offline example, and basic API routes with the provider client mocked. GitHub Actions runs the suite automatically when workflows are enabled for this fork.

---

## Running the Application

Start the FastAPI server from the project root:

```bash
uvicorn api:app --reload
```

Then open:

```text
http://127.0.0.1:8000
```

FastAPI interactive documentation is available at:

```text
http://127.0.0.1:8000/docs
```

---

## API Endpoints

### Health Check

```http
GET /api/health
```

Returns the current API status.

### Start Analysis

```http
POST /api/start
```

Form fields:

- `cv` — PDF CV file
- `target_role` — desired role
- `location` — desired job location

The endpoint runs the first workflow stage and normally returns:

- a `thread_id`
- discovered jobs
- workflow execution logs
- a status indicating that the graph is waiting for job selection

### Select Job and Resume Workflow

```http
POST /api/select-job
```

JSON body:

```json
{
  "thread_id": "your-thread-id",
  "selected_job_index": 0
}
```

This resumes the interrupted LangGraph workflow and runs the remaining analysis.

---

## Final Output

The completed analysis includes information such as:

- candidate profile summary
- detected skills
- estimated experience level
- selected job and company
- required and preferred skills
- matching skills
- missing required skills
- evidence gaps
- skill coverage percentage and evidence-present coverage
- versioned per-requirement matching trace
- priority skill gaps
- recommended learning order
- recommended portfolio project
- next action
- application recommendation

---

## Validation and Reliability

SkillGap AI includes several safeguards to reduce unsupported outputs:

- structured Pydantic outputs for LLM agents
- deterministic validation of important fields
- explicit skill evidence extraction
- deterministic skill matching and coverage calculation
- job-result validation
- limited retry counters
- Supervisor review stages
- controlled failure paths when outputs cannot be validated
- no automatic invention of job location when the search result does not provide one reliably

---

## Current Limitations

- The current demo accepts **PDF CV files only**.
- Scanned PDFs without extractable text may not work because the application does not currently perform OCR.
- Job quality depends on the search results returned by Tavily.
- LLM output quality depends on the OpenRouter model configured in `.env`.
- The current checkpoint store uses LangGraph's in-memory saver, so workflow state is not intended as persistent production storage.
- The demo has no authentication. For a public deployment, add access controls, request limits, retention/deletion controls, and appropriate privacy disclosures before accepting real CVs.
- Live job discovery and LLM extraction require valid provider credentials; the offline tests do not establish live provider accuracy.
- Skill coverage is not a hiring decision, and lexical skill aliases are not a substitute for assessing experience or proficiency.

---

## Requirements

The main Python dependencies are listed in `requirements.txt`:

```text
langchain-core
langchain-openai
pydantic
typing-extensions
python-dotenv
tavily-python
langgraph
fastapi
uvicorn
python-multipart
pypdf
```

---

## Future Improvements

Possible next steps include:

- persistent checkpoint storage
- authentication and user accounts
- saved analysis history
- support for DOCX CVs
- OCR support for scanned CVs
- improved job-source filtering
- expanded integration tests for graph routing, retries, and live providers
- deployment configuration for production environments

---

## License

No explicit license is included in the upstream repository. Confirm licensing with the original team before redistributing or licensing the project independently.
