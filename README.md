# ForgeAI — Autonomous Agent Factory & QA Harness

## 1. Problem Statement & Objectives

Building reliable domain-specific AI assistants usually requires manual prompt engineering, retrieval tuning, tool wiring, and ad-hoc manual testing. Small local open models (such as `qwen2.5:3b` running locally on consumer GPUs) make automation harder because they frequently misclassify ungroundable requests, attach irrelevant tools, generate malformed JSON, emit hallucinated numbers, or suffer from judge position/verbosity bias.

**ForgeAI** automates the full agent lifecycle from a **one-paragraph user brief** and a **document folder** without blind trust in LLM judgments:

1. **Intake Interviewer & Groundability Guard:** Asks up to 5 clarifying questions (or auto-infers defaults unattended) and blocks/flags capabilities unsupported by the corpus before spending compute on agent generation.
2. **Declarative Agent Generation + Tool Defect Guard:** Outputs a self-contained `agent_definition.json` (system prompt, chunking/retrieval parameters, tool allowlist, output contract) while blocking unnecessary tool attachments.
3. **Source-Verified Evaluation Generation:** Auto-generates `>= 20` stratified eval cases (`answerable`, `multi_doc`, `out_of_scope`, `edge_case`) cross-checked against document chunks.
4. **Hardened Evaluation & Self-Diagnosing Critic-Optimizer:** Combines deterministic vetoes (citations, novel numbers, refusal regex, output contract) with an isolated LLM judge (`judge_model`), classifies failures into 4 buckets (`retrieval_miss`, `prompt_defect`, `hallucination`, `wrong_refusal`), applies surgical patches (max 3 iterations), and rolls back regressions.
5. **Honest Reporting & Runnable Generic Agent:** Reports remaining failure cases transparently (`final_report.md`) and ships a generic CLI/UI `AgentRunner` capable of running any produced `agent_definition.json`.
6. **Operational Lab Features:** 3-prompt tournament with position-swapped pairwise judging, token & wall-clock budget guards, interactive human checkpoint, factory vs. human baseline evaluation, and corpus regression testing.

---

## 2. Deliverables

| Item | Link |
|---|---|
| GitHub repository | https://github.com/FelixMathew/forgeai-agent-factory |
| Demo video  | https://drive.google.com/file/d/1ES-NQvBY9oh_zqAeLRJrOyTwGr1mfoW_/view?usp=sharing |
| Hosted app (Streamlit Community Cloud / HF Spaces) | https://forgeai-agent-factory-6a3uou82hfdo5p3bx8xb9r.streamlit.app |

---

## 3. System Architecture & Component Responsibilities

```mermaid
flowchart LR
    A["Brief + Docs Folder"] --> B["1. Intake Interviewer<br/>(forgeai/pipeline/intake.py)"]
    B --> C["2. Groundability Guard<br/>(evaluate_groundability)"]
    C -- "UNGROUNDABLE / Rejected" --> X["Halt: groundability_blocked.md"]
    C -- "GROUNDABLE / PARTIAL_FLAGGED" --> H["Human Checkpoint<br/>(CLI Edit or UI Form)"]
    H --> D["3. Agent Generator + Tool Guard<br/>(generator.py / tools/registry.py)"]
    D --> E["4. Verified Eval Generator<br/>(eval_generator.py)"]
    E --> T["5. Prompt Tournament<br/>(orchestrator.py, optional)"]
    T --> F["6. Hybrid Judge<br/>(pipeline/judge.py)"]
    F --> G["7. Critic-Optimizer Loop<br/>(optimizer.py, <=3 iters + rollback)"]
    G --> F
    G --> R["8. Honest Report & Artifacts<br/>(reporter.py)"]
    R --> S["9. Generic Chat / Baseline / Regression<br/>(agent_runner.py, baseline.py, regression.py)"]
```

| Module / File | Responsibility |
|---|---|
| [`forgeai/config.py`](forgeai/config.py) | Loads `.env` and defines `LLMConfig`, `FactoryBudgetConfig`, and workspace path constants (`PROJECT_ROOT`, `DEFAULT_RUNS_DIR`, `DEFAULT_DEMOS_DIR`). |
| [`forgeai/schemas/models.py`](forgeai/schemas/models.py) | Pydantic v2 data contracts across every stage (`CorpusInventory`, `RequirementsDoc`, `AgentDefinition`, `EvalCase`, `AgentResponse`, `JudgeVerdict`, `IterationScorecard`, `OptimizationChange`, `BudgetState`, `RegressionReport`). |
| [`forgeai/llm/client.py`](forgeai/llm/client.py) & [`json_repair.py`](forgeai/llm/json_repair.py) | HTTP client (`httpx`) for Ollama (`/api/chat`, `/api/tags`) and OpenAI-compatible endpoints (`/chat/completions`, `/models`), retry logic, `BudgetState` token/time enforcement, and balanced-brace / code-fence / `ast.literal_eval` JSON repair. |
| [`forgeai/ingestion/loader.py`](forgeai/ingestion/loader.py) | Reads `.pdf` (PyMuPDF + lazy `pdfplumber` fallback), `.csv` (`pandas`), `.txt`, `.md`, and `.json`, capturing section/page provenance and multi-section previews. |
| [`forgeai/ingestion/chunker.py`](forgeai/ingestion/chunker.py) & [`retriever.py`](forgeai/ingestion/retriever.py) | Paragraph/sentence/fixed-char text chunking with word-boundary overlap, CSV row-group chunking, and `HybridRetriever` combining saturating-normalized Okapi BM25 (`raw / (raw + 6.0)`), TF-IDF 1–2 gram cosine similarity, and exact code/SKU boosting (`+0.18`). |
| [`forgeai/tools/`](forgeai/tools/registry.py) | Allowlist-enforced tool dispatcher and 4 tools: [`csv_lookup.py`](forgeai/tools/csv_lookup.py), [`calculator.py`](forgeai/tools/calculator.py) (AST evaluator with overflow guard), [`weather_api.py`](forgeai/tools/weather_api.py) (keyless Open-Meteo HTTPS API), and [`current_date.py`](forgeai/tools/current_date.py), gated by deterministic `Tool Defect Guard`. |
| [`forgeai/prompts/`](forgeai/prompts/__init__.py) | Committed versioned prompt templates for intake, groundability, agent synthesis, prompt tournament, eval generation, combined/pairwise judging, surgical critic patches, and demo document synthesis. |
| [`forgeai/pipeline/`](forgeai/pipeline/__init__.py) | End-to-end orchestration (`orchestrator.py`), intake & groundability (`intake.py`), agent & tournament generator (`generator.py`), verified eval builder (`eval_generator.py`), hardened judge (`judge.py`), critic-optimizer (`optimizer.py`), scorecard & markdown reporter (`reporter.py`), human baseline comparison (`baseline.py`), and corpus-update regression testing (`regression.py`). |
| [`forgeai/runtime/agent_runner.py`](forgeai/runtime/agent_runner.py) | Declarative agent execution engine supporting multi-step `TOOL_CALL:` execution, allowlist checks, citation scanning, regex refusal detection, and output-contract validation. |
| [`forgeai/cli.py`](forgeai/cli.py) | Typer + Rich CLI (`check-llm`, `build`, `chat`, `eval`, `compare-baseline`, `regress`, `ui`). |
| [`app.py`](app.py) & [`forgeai/ui/`](forgeai/ui/__init__.py) | Enterprise Streamlit dashboard with collapsible sidebar config, connection popover, `Factory Builder`, `Generic Chat Runner`, `Scorecard & Honest Report`, `Regression & Baseline Lab`, `Runs & History`, and `Tools Registry` views. |
| [`scripts/generate_demo_docs.py`](scripts/generate_demo_docs.py) | Generates deterministic PDF/CSV/brief fixtures for Demo 1 (HR policies + v2 revision + human baseline), Demo 2 (Ship-spares CSV + 2 supplier contracts), and Demo 3 (groundability block test). |

---

## 4. Technology Stack & Rationale

| Choice | Why Used in ForgeAI |
|---|---|
| **PyMuPDF + pdfplumber** | PyMuPDF (`fitz`) parses text rapidly; `pdfplumber` opens lazily only on sparse/table-heavy pages where PyMuPDF extracts under 30 characters. |
| **Okapi BM25 (`rank-bm25`) + TF-IDF (`scikit-learn`)** | Runs 100% CPU-locally with zero embedding-model download/VRAM contention alongside `qwen2.5:3b`, handles exact SKUs/policy codes reliably, and uses saturating BM25 normalization (`raw / (raw + 6.0)`) so out-of-scope queries stay below `score_threshold`. |
| **Raw `httpx` over Ollama & OpenAI REST** | Avoids heavy SDK lock-in while allowing identical code to run offline against Ollama and in cloud deployments (Groq, OpenRouter, Together, HF Inference) with retry and timeout control. |
| **Pydantic v2 (`forgeai/schemas/models.py`)** | Enforces typed validation on JSON repaired from small LLMs (`llm.chat_json`) and clean serialization of all run artifacts. |
| **AST-Evaluated `calculator`** | Safely computes totals, currency strings, and percentages (`5%` -> `(5/100)`) without ever passing model output to `eval()`. |
| **Typer + Rich & Streamlit** | Typer gives scriptable unattended/interactive CLI workflows (`python -m forgeai`), while Streamlit enables zero-build deployment for interactive inspection and chat testing. |

---

## 5. End-to-End Data Flow

1. **Input & Validation:** User submits a brief and either selects a demo folder or uploads `.pdf`, `.csv`, `.txt`, `.md`, `.json` files (`.streamlit/config.toml` and `app.py` enforce a 25 MB per-file cap and sanitized paths into `runs/<run_name>/docs`).
2. **Corpus Inspection:** `inspect_and_load_corpus()` extracts text sections, CSV column schemas, headings, and multi-section previews into `CorpusInventory` and `LoadedDocument` objects.
3. **Intake & Groundability Audit:** `run_intake()` generates `<= 5` clarifying questions (`auto_inferred` unattended, stdin prompt in interactive CLI, or editable form in UI Interactive mode), synthesizes a requirements draft, and runs `evaluate_groundability()`.
   - Zero corpus domain overlap or `UNGROUNDABLE` stops generation immediately and writes `groundability_blocked.md`.
   - `PARTIAL_FLAGGED` copies unsupported topics into `must_refuse_topics` (or halts if `--strict-groundability` is enabled).
4. **Declarative Generation & Tool Selection:** `select_tools_for_agent()` gathers LLM recommendations and applies deterministic capability/keyword gates (`csv_lookup` requires CSV files; `open_meteo` and `current_date` require explicit brief/scope signal; `calculator` requires numeric/quote signal or CSV + LLM intent). `generate_agent_definition()` writes initial prompt, retrieval config, and output contract.
5. **Verified Eval Synthesis:** `generate_eval_set()` samples chunks round-robin and cross-document pairs, generating `>= 20` cases across `answerable`, `multi_doc`, `out_of_scope`, and `edge_case`. Numerical/token overlap checks drop unverified facts, and out-of-scope questions are discarded if corpus retrieval similarity `>= 0.16`.
6. **Prompt Tournament (Optional):** `run_prompt_tournament()` generates up to 3 prompt strategies (`initial_synthesized`, `strict_extractive`, `concise_operator` / `structured_analyst`), scores a stratified subset, and runs position-swapped `(A,B)` + `(B,A)` pairwise checks on top-2 non-refusal cases when remaining budget exceeds 30%.
7. **Critic-Optimizer Loop:** `run_critic_optimizer()` scores iteration 0 on all eval cases, then iterates up to 3 times while pass rate `< target_pass_rate` (default `0.92`) and remaining budget `>= 12%`. Each iteration picks a dominant failure category (`retrieval_miss` tunes retrieval config; `prompt_defect`, `hallucination`, or `wrong_refusal` applies a targeted prompt patch with deterministic fallback), re-evaluates, and rolls back if `mean_score` regresses without pass-rate improvement (stopping early on 2 consecutive gains `< 1.5%`).
8. **Artifacts & Runtime:** `save_run_artifacts()` persists 11–12 JSON/Markdown artifacts (`requirements.*`, `agent_definition.json`, `eval_set.json`, `scorecard.*`, `iteration_log.*`, `final_verdicts.json`, `budget.json`, `final_report.md`, and optional `tournament_results.json`), which `AgentRunner`, `compare_factory_vs_human()`, and `run_regression_check()` consume directly.

---

## 6. Installation & Startup Instructions

### Local Python Setup

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
pip install --no-deps -e .   # optional: installs the `forgeai` CLI globally inside the venv
```

### Start Local Ollama (or Configure OpenAI-Compatible Endpoint)

```powershell
ollama pull qwen2.5:3b
ollama serve
python -m forgeai check-llm --provider ollama --model qwen2.5:3b
```

For cloud/OpenAI-compatible providers (Groq, OpenRouter, Together, HF Inference):

```powershell
python -m forgeai check-llm --provider openai_compatible --base-url https://api.groq.com/openai/v1 --model llama-3.1-8b-instant --api-key $env:GROQ_API_KEY
```

### CLI & UI Usage

```powershell
# Build unattended end-to-end
python -m forgeai build --docs demos\demo_1_hr_policy\docs --brief "Answer shore HR policy questions strictly from handbooks." --out runs\my_agent --unattended

# Build interactively (<= 5 stdin Q&A + Human Checkpoint)
python -m forgeai build --docs path\to\docs --brief "..." --out runs\my_agent

# Chat with any built agent_definition.json
python -m forgeai chat -d demos\demo_2_ship_spares\artifacts\agent_definition.json

# Evaluate, compare against human baseline, or run corpus regression check
python -m forgeai eval -d demos\demo_1_hr_policy\artifacts\agent_definition.json -e demos\demo_1_hr_policy\artifacts\eval_set.json
python -m forgeai compare-baseline --artifacts demos\demo_1_hr_policy\artifacts --human-def demos\demo_1_hr_policy\human_baseline_agent.json
python -m forgeai regress --artifacts demos\demo_1_hr_policy\artifacts --new-docs demos\demo_1_hr_policy\docs_v2_policy_update

# Launch Streamlit Web UI (http://localhost:8501)
python -m forgeai ui
# or directly:
streamlit run app.py
```

### Docker Container Hosting

[`Dockerfile`](Dockerfile) builds Python 3.11-slim with port `8501` exposed (`.dockerignore` excludes `.venv`, `.git`, `runs`, `.env`, and `.streamlit/secrets.toml`):

```bash
docker build -t forgeai .
docker run -p 8501:8501 -e FORGEAI_PROVIDER=openai_compatible -e FORGEAI_BASE_URL=... -e FORGEAI_MODEL=... -e FORGEAI_API_KEY=... forgeai
```

---

## 7. Configuration & Environment Variables

See [`.env.example`](.env.example) for a template without secrets. Both environment variables (via `python-dotenv`) and Streamlit `.streamlit/secrets.toml` are supported (with environment variables taking precedence in [`app.py`](app.py)):

| Variable | Default | Purpose |
|---|---|---|
| `FORGEAI_PROVIDER` | `ollama` | `ollama` or `openai_compatible` |
| `FORGEAI_BASE_URL` | `http://localhost:11434` | Ollama base URL or OpenAI-compatible API base URL |
| `FORGEAI_MODEL` | `qwen2.5:3b` | Primary model for intake, generation, optimization, and agent runtime |
| `FORGEAI_JUDGE_MODEL` | `qwen2.5:3b` | Judge model (set independently for self-preference isolation) |
| `FORGEAI_API_KEY` | `ollama` | API bearer token for `openai_compatible` endpoints (never commit real keys) |
| `FORGEAI_MAX_TOKENS` | `180000` | Maximum cumulative token budget per factory run |
| `FORGEAI_MAX_SECONDS` | `900` | Maximum wall-clock budget (seconds) per factory run |

> Note: Committed Demo 1 and Demo 2 runs under `demos/` were executed earlier with expanded limits (`350000` tokens / `1800s`) so all tournament + optimization stages could run locally on `qwen2.5:3b`.

---

## 8. Testing Methodology & Verified Results

### Offline Automated Test Suite (Deterministic Mock LLM & Tool Unit Tests)

Run without GPU or network access:

```powershell
pytest -v
```

Covers document ingestion (`loader.py`), hybrid BM25+TF-IDF retrieval (`retriever.py`), safe AST calculator & CSV/date/Open-Meteo HTTP-mocked tools (`tools/`), Tool Defect Guard (`registry.py`), groundability blocking/flagging (`intake.py`), judge anti-bias & citation/numeric hallucination rules (`judge.py`), tool-loop synthesis (`agent_runner.py`), and end-to-end factory -> chat -> human baseline -> regression workflow (`test_end_to_end_mock.py`).

### Committed Live Evaluation Runs (`qwen2.5:3b` via Ollama)

| Metric | Demo 1: HR Policy Assistant | Demo 2: Ship-Spares Procurement | Demo 3: Groundability Block Test |
|---|---|---|---|
| **Corpus** | 3 PDFs (leave, travel & expense, hybrid/IT/conduct) | 1 CSV (`18` SKUs) + 2 supplier contract PDFs | 1 unrelated plant-care PDF |
| **Attached Tools** | None (pure RAG; all 4 rejected by guard) | `csv_lookup` + `calculator` (weather/date rejected) | Halted prior to generation |
| **Prompt Winner** | `structured_analyst` | `structured_analyst` | N/A |
| **Final Pass Rate / Score** | **81.8%** (`18/22`), mean score `0.852`, grounding `86.4%`, refusal `95.5%` | **59.1%** (`13/22`), mean score `0.819`, grounding `81.8%`, refusal `95.5%` | **Blocked (`UNGROUNDABLE`)** |
| **Trajectory** | `77.3%` -> `86.4%` -> `77.3%` (rolled back) -> **`81.8%`** (`264,263` tokens, `986.9s`, `224` calls) | `45.5%` -> `54.5%` -> **`59.1%`** (stopped `<12%` token budget: `341,044/350,000` tokens, `964.1s`, `192` calls) | Saved `groundability_blocked.md` |
| **Report** | [`final_report.md`](demos/demo_1_hr_policy/artifacts/final_report.md) | [`final_report.md`](demos/demo_2_ship_spares/artifacts/final_report.md) | [`groundability_blocked.md`](demos/demo_3_ungroundable_test/artifacts/groundability_blocked.md) |

- **Factory vs. Human Baseline (Demo 1 — [`baseline_comparison.md`](demos/demo_1_hr_policy/artifacts/baseline_comparison.md)):** Factory passed **81.8%** (`score=0.874`, refusal `95.5%`, contract `100.0%`) vs. hand-crafted baseline **54.5%** (`score=0.668`, refusal `59.1%`, contract `81.8%`), winning **14–2** (`6` ties).
- **Regression Check (Demo 1 — [`regression_report.md`](demos/demo_1_hr_policy/artifacts/regression_report.md)):** Re-running saved evals against revised leave policies ([`docs_v2_policy_update/`](demos/demo_1_hr_policy/docs_v2_policy_update)) dropped pass rate **81.8% -> 68.2% (`-13.6%`)**, flagging 5 broken cases (`EV-03`, `EV-04`, `EV-07`, `EV-11`, `EV-22`).

---

## 9. Known Limitations & Future Improvements

- **Small-Model Reasoning & Judging Ceiling:** Running both generator and judge on `qwen2.5:3b` still leaves errors on multi-hop CSV + PDF discount/fee quotes (Demo 2: `59.1%` pass rate) and occasional noisy LLM judge checks (`final_report.md` lists every failing case). Using a stronger model (`judge_model` isolation with `7B+` or Groq `llama-3.1-8b-instant`) directly improves precision.
- **UI Interactive Mode vs. CLI Interactive Mode:** Because Streamlit reruns statelessly, the UI's Interactive mode auto-generates default answers for `<= 5` clarifying questions first and lets users edit all answers and requirements in the Human Checkpoint form, whereas CLI `build` (without `--unattended`) prompts interactively via stdin before requirements synthesis.
- **Lexical Retrieval Boundary:** Hybrid BM25 + TF-IDF avoids GPU/network overhead but relies on term overlap; heavy synonym/paraphrase mismatches rely on `query_expansion` stemming. Dense embeddings or cross-encoder reranking are straightforward drop-in upgrades inside `HybridRetriever`.
- **Single-Turn Evaluation vs. Multi-Turn Chat Memory:** `AgentRunner` supports passing `chat_history[-6:]` in interactive chat, whereas `eval_generator.py` and `evaluate_agent()` test single-turn QA cases.
- **Sequential Evaluation Speed:** Full 22-case builds with tournament + 3 optimization iterations make ~190–225 sequential HTTP calls (`~16 min` locally on `qwen2.5:3b` at `~4.5–7.2s/turn`). Supporting async concurrency (`httpx.AsyncClient`) for OpenAI-compatible cloud providers would reduce wall-clock runtime significantly.
