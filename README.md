# BriefReady — Round 2 Flagship MVP

BriefReady converts a pasted informal client request (WhatsApp, Slack, or email) into a transparent **0–100 Clarity Score**, evidence-grounded requirement findings, an editable completeness checklist, live anti-hallucination verification, interactive Plotly analytics, and risk-ranked clarifying questions.

## Run locally

```powershell
cd C:\Users\rajdi\OneDrive\Desktop\code-hackathon
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -m streamlit run app.py
```

Open the local URL shown by Streamlit (`http://localhost:8501`).

## Key Features (Upgraded Round 2 Build)

- **8-Section Executive Streamlit UI** — Midnight Slate + Royal Cobalt + Electric Cyan theme (`Space Grotesk` / `Plus Jakarta Sans` / `JetBrains Mono`), sticky glass navbar, centered editorial hero + live proof strip, 6 one-click scenario presets, live 6-stage NLP pipeline ribbon, animated SVG Clarity Score ring, *Before → After* showcase, comparison cards, Round 3 roadmap, and 3-column footer.
- **spaCy + Domain Regex NER** — Segments informal chat/email sentences and extracts dates, money (`$`, `₹`, `Rs.`, `€`, `£`), URLs, emails, quantities, and platforms.
- **Upgraded ML Requirement Classifier** — `FeatureUnion` (`word 1–2` + `char_wb 3–5` TF-IDF) + balanced `LogisticRegression` trained on **120 labeled requests** (`data/synthetic_requests.csv`), with deterministic lexicon fallback.
- **Expanded Vagueness Lexicon (57+ Phrases)** — Detects subjective adjectives, unanchored timelines, open-ended scope, and unowned actions, rendered in a live XSS-safe **Text X-Ray**.
- **Deterministic RapidFuzz Quote Guardrail & Pydantic Validation** — Verifies every finding against the source text at an adjustable sidebar threshold (default `72%`), auto-downgrading invalid/ungrounded records to `Missing`. Includes an interactive **Guardrail Lab** & 3-claim stress test.
- **Weighted 6-Field Completeness Matrix & Clarity Score (0–100)** — Audits *Scope*, *Pages / Features*, *Content Owner*, *Deadline*, *Budget*, and *Definition of Done* with missing-decision guardrail caps (max `76` / max `48`).
- **Editable Tables, Copy & Multi-Format Exports** — In-browser `st.data_editor` tables, clipboard copy, ready-to-send client follow-up message, and `.csv`, `.md`, and `.html` downloads.
- **Live Interactive Benchmarks** — Computes stratified **5-fold CV** metrics dynamically with Plotly **Per-Class F1** bar chart and **Confusion Matrix** heatmap.

## Validate

```powershell
python -m unittest discover -s tests -v
```

Latest verified test run: **12/12 tests passing** (`2.52s`, `OK`).

## Round 2 Evaluation Summary (5-Fold Stratified CV)

- Dataset: **120 synthetic labeled requests** (30 per class across *Deliverables*, *Constraints*, *Timeline*, *Responsibility*)
- **CV Accuracy:** `75.8%` | **Weighted Precision:** `0.761` | **Weighted Recall:** `0.758` | **Weighted F1:** `0.757` *(improved from baseline `0.615` F1 on 60 rows / 3-fold CV)*
- Per-class F1: *Deliverables* `90.0%` · *Responsibility* `75.9%` · *Timeline* `72.7%` · *Constraints* `64.3%`

## Submission Links

- Working project: `https://briefready-w3ohvrrpjqqqrwmpgenqrp.streamlit.app`
- Source repository: `https://github.com/CodeCrafter3-0-2/Smartpaths_CC3H-143`
- Updated PDF: `BriefReady_Round_2_Submission.pdf`

## Changes From the Original Plan

- Remains 100% Streamlit-first rather than introducing a separate frontend framework.
- Expanded dataset from 60 rows (3-fold CV, `F1 0.615`) to **120 rows (5-fold CV, `F1 0.757`)** with `word + char_wb` TF-IDF and balanced Logistic Regression.
- Added domain regex NER alongside spaCy, expanded vagueness lexicon (`11 → 57+` terms), live Text X-Ray, and Pydantic auto-downgrading.
- Added interactive **Guardrail Lab** (adjustable threshold + 3-claim hallucination stress test).
- Added `.md` and `.html` exports alongside `.csv` and clipboard copy, plus interactive Plotly per-class F1 and confusion matrix visualizations.
- No external LLM or API key is used, preventing silent assumptions and external data exposure.

## Round 3 Priorities

1. Expand to **300+ anonymized real-world freelance requests**, benchmark transformer embeddings vs. TF-IDF + LogReg, and publish threshold curves.
2. Add **multi-turn thread diffing** (follow-up client replies + scope creep delta) and Hinglish/multilingual sentence support.
3. Public cloud deployment, PDF/DOCX brief uploads, user feedback from freelancers, accessibility audit, and gated rewrite assist behind RapidFuzz checks.
