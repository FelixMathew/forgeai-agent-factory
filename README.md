# ForgeAI — The Agent That Builds Agents

ForgeAI takes a **one-paragraph brief** and a **folder of documents** and, without supervision, produces a **working, tested agent**: system prompt, retrieval configuration, tool selection, output contract, and a generated eval set. It then grades that agent, works out why each failure happened, applies targeted fixes for up to 3 iterations, and writes a report that says what still fails.

Every stage runs on a **small local open model** (`qwen2.5:3b` via Ollama on a 6 GB laptop GPU). Because that model makes mistakes, the pipeline doesn't trust it: deterministic guards check each LLM decision.

---

## Deliverables

| Item | Link |
|---|---|
| GitHub repository | _add your repo URL here_ |
| Demo video (3–8 min) | _add your video URL here_ |
| Hosted app (Streamlit Community Cloud / HF Spaces) | _add your hosted URL here_ |

---

## Architecture

```mermaid
flowchart LR
    A["Brief + Docs folder"] --> B["1. Intake Interviewer<br/>(max 5 questions)"]
    B --> C["2. Groundability Guard"]
    C -- "UNGROUNDABLE" --> X["Stop: groundability_blocked.md"]
    C -- "GROUNDABLE / PARTIAL" --> H["Human Checkpoint<br/>(optional)"]
    H --> D["3. Agent Generator<br/>+ Tool Selector + Defect Guard"]
    D --> E["4. Eval Generator<br/>(20+ source-verified cases)"]
    E --> T["Prompt Tournament<br/>(3 candidates)"]
    T --> F["5. Judge<br/>(deterministic + LLM)"]
    F --> G["6. Critic-Optimizer<br/>(max 3 iters, rollback)"]
    G --> F
    G --> R["7. Honest Report + artifacts"]
    R --> S["8. Generic Chat Runner<br/>(CLI + Streamlit)"]
```

| # | Requirement | Where it lives |
|---|---|---|
| 1 | Intake interviewer (at most 5 questions, CLI dialogue, structured requirements) | [`forgeai/pipeline/intake.py`](forgeai/pipeline/intake.py), prompts in [`forgeai/prompts/intake.py`](forgeai/prompts/intake.py) |
| 2 | Groundability guard | `evaluate_groundability()` in [`intake.py`](forgeai/pipeline/intake.py), prompt in [`prompts/groundability.py`](forgeai/prompts/groundability.py) |
| 3 | Declarative agent generator + tool selection | [`pipeline/generator.py`](forgeai/pipeline/generator.py), [`tools/registry.py`](forgeai/tools/registry.py) |
| 4 | Eval generator (20+ cases, committed prompts) | [`pipeline/eval_generator.py`](forgeai/pipeline/eval_generator.py), [`prompts/eval_gen.py`](forgeai/prompts/eval_gen.py) |
| 5 | Hardened judge | [`pipeline/judge.py`](forgeai/pipeline/judge.py), [`prompts/judge.py`](forgeai/prompts/judge.py) |
| 6 | Critic–optimizer loop (classify, targeted fix, re-run, log) | [`pipeline/optimizer.py`](forgeai/pipeline/optimizer.py) |
| 7 | Honest reporting | [`pipeline/reporter.py`](forgeai/pipeline/reporter.py) |
| 8 | Runnable generic chat runner | [`runtime/agent_runner.py`](forgeai/runtime/agent_runner.py), `forgeai chat`, Streamlit "Chat Runner" tab |
| 9 | Two full demos, committed | [`demos/demo_1_hr_policy/artifacts`](demos/demo_1_hr_policy/artifacts), [`demos/demo_2_ship_spares/artifacts`](demos/demo_2_ship_spares/artifacts) |

### Stretch goals (all six implemented)

| Stretch goal | Implementation |
|---|---|
| Prompt tournament | `run_prompt_tournament()` in [`orchestrator.py`](forgeai/pipeline/orchestrator.py): 3 candidate prompts scored on a stratified eval subset, plus pairwise judging run in both orders |
| Budget enforcement | `BudgetState` + `LLMClient.check_budget()` (tokens and wall-clock); the optimizer stops early when the gain falls below 1.5% twice in a row or less than 12% of the budget remains |
| Human checkpoint | `forgeai build` without `--unattended` (CLI approve/edit/cancel), or "Interactive" mode in the UI |
| Factory vs human baseline | [`pipeline/baseline.py`](forgeai/pipeline/baseline.py) + hand-written [`human_baseline_agent.json`](demos/demo_1_hr_policy/human_baseline_agent.json) |
| Regression mode | [`pipeline/regression.py`](forgeai/pipeline/regression.py) + changed docs in [`docs_v2_policy_update/`](demos/demo_1_hr_policy/docs_v2_policy_update) |
| UI + hosting | [`app.py`](app.py) (Streamlit: Factory / Chat Runner / Scorecard / Regression & Baseline Lab), plus a [`Dockerfile`](Dockerfile) |

---

## How ForgeAI checks its own pipeline

The assignment asks for a pipeline that can catch itself getting things wrong. Each LLM stage has a deterministic check behind it:

| Risk | Defense |
|---|---|
| Groundability guard is too lenient | Lexical brief/corpus overlap check; capabilities the LLM marks *unsupported* force `PARTIAL_FLAGGED` and are added as **must-refuse** rules; zero supported capabilities forces `UNGROUNDABLE` |
| Tool bloat (weather tool on an HR agent) | **Tool Defect Guard**: `csv_lookup` needs CSVs in the corpus; `open_meteo` and `current_date` need explicit keyword evidence in the brief or requirements. LLM suggestions without evidence are overridden, and the override is recorded in the audit |
| Eval generator invents facts | Every `expected_key_fact` is checked against the source chunk (numbers must appear verbatim, or enough content tokens must overlap). Fragmentary facts are dropped. Out-of-scope questions that retrieval scores as well covered by the corpus are discarded |
| Judge position bias | Retrieved context is shuffled per case for the grounding audit; tournament comparisons run both (A,B) and (B,A), and inconsistent verdicts count as a **TIE** |
| Judge verbosity bias | Each expected fact is checked individually against the answer; markdown padding is stripped before judging; long answers with low fact coverage are penalized |
| Judge self-preference | Hard deterministic vetoes the LLM cannot overrule: fabricated-citation check, unsupported-number detector, regex refusal detector, contract checks. `judge_model` can be set to a different model |
| Optimizer makes things worse | Each patch is re-evaluated on the full set and **rolled back** if the score drops. Fixes are targeted by failure category; the agent is never regenerated from scratch |
| Small model emits broken JSON | `extract_and_repair_json()` handles code fences, balanced-brace extraction, truncated output, trailing commas and Python literals, and re-prompts with schema hints on failure |

### Failure classification (requirement 6)

| Category | Deterministic rule |
|---|---|
| `retrieval_miss` | Expected source documents or facts are missing from the top-k chunks (source recall < 0.5 or context fact coverage < 0.45) → **fix:** retrieval config (top_k, threshold, query expansion, BM25/TF-IDF balance, overlap) |
| `prompt_defect` | Evidence was retrieved but the answer missed facts or broke the contract → **fix:** surgical prompt patch |
| `hallucination` | Fabricated citations, unsupported numbers, or LLM grounding audit failure → **fix:** anti-hallucination patch, temperature 0, higher threshold |
| `wrong_refusal` | Under-refusal (answered out-of-scope) or over-refusal (refused although evidence was retrieved) → **fix:** refusal calibration patch |

---

## Quick start

### 1. Install

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Start a local open model

```powershell
# https://ollama.com/download
ollama pull qwen2.5:3b
ollama serve
python -m forgeai check-llm --provider ollama --model qwen2.5:3b
```

Any **OpenAI-compatible** open-model endpoint (Groq, OpenRouter, Together, HF Inference) also works; see [`.env.example`](.env.example):

```powershell
python -m forgeai build ... --provider openai_compatible --base-url https://api.groq.com/openai/v1 --model llama-3.1-8b-instant --api-key $env:GROQ_API_KEY
```

### 3. Build an agent from an unseen brief + folder (unattended)

```powershell
python -m forgeai build --docs path\to\docs --brief "I need an assistant that ..." --out runs\my_agent --unattended
```

Leave out `--unattended` to get the **interactive intake dialogue** (at most 5 questions) and the **human checkpoint**, where you approve or edit the requirements before generation continues.

Useful flags: `--max-tokens`, `--max-seconds`, `--max-iterations (≤3)`, `--num-evals (≥20)`, `--strict-groundability`, `--judge-model`, `--no-tournament`.

### 4. Chat with any produced agent

```powershell
python -m forgeai chat -d demos\demo_2_ship_spares\artifacts\agent_definition.json
```

### 5. Other commands

```powershell
python -m forgeai eval -d <agent_definition.json> -e <eval_set.json>
python -m forgeai compare-baseline --artifacts demos\demo_1_hr_policy\artifacts --human-def demos\demo_1_hr_policy\human_baseline_agent.json
python -m forgeai regress --artifacts demos\demo_1_hr_policy\artifacts --new-docs demos\demo_1_hr_policy\docs_v2_policy_update
python -m forgeai ui            # Streamlit web UI
pytest -v                       # 15 offline tests (mock LLM, no GPU needed)
```

---

## Demonstrations (committed artifacts — executed on `qwen2.5:3b`)

| | Demo 1: HR Policy Assistant | Demo 2: Ship-Spares Procurement | Demo 3: Groundability block |
|---|---|---|---|
| Corpus | 3 PDFs (leave, travel & expense, hybrid/IT/conduct) | 1 CSV catalogue (18 SKUs) + 2 supplier contract PDFs | 1 unrelated PDF (office plant care) |
| Tools attached | **none** (pure RAG); all 4 rejected with reasons | `csv_lookup` + `calculator` (weather and date rejected) | n/a |
| Prompt winner | `structured_analyst` | `structured_analyst` | n/a |
| Final Pass Rate / Score | **81.8%** (`18/22`), score `0.852`, refusal `95.5%` | **59.1%** (`13/22`), score `0.819`, refusal `95.5%` | **Blocked (`UNGROUNDABLE`)** |
| Optimization Trajectory | `77.3%` -> `86.4%` -> `77.3%` (rolled back) -> **`81.8%`** | `45.5%` -> `54.5%` -> **`59.1%`** (stopped at token budget `<12%`) | Halted before agent generation |
| Report | [`final_report.md`](demos/demo_1_hr_policy/artifacts/final_report.md) | [`final_report.md`](demos/demo_2_ship_spares/artifacts/final_report.md) | [`groundability_blocked.md`](demos/demo_3_ungroundable_test/artifacts/groundability_blocked.md) |

### Stretch results (Demo 1)

- **Factory vs Human Baseline ([`baseline_comparison.md`](demos/demo_1_hr_policy/artifacts/baseline_comparison.md)):** ForgeAI achieved **81.8%** (`score=0.874`, refusal `95.5%`, contract `100.0%`) vs hand-written human baseline **54.5%** (`score=0.668`, refusal `59.1%`, contract `81.8%`), winning **14–2** head-to-head (6 ties).
- **Regression Mode ([`regression_report.md`](demos/demo_1_hr_policy/artifacts/regression_report.md)):** Against updated policies ([`docs_v2_policy_update/`](demos/demo_1_hr_policy/docs_v2_policy_update) reducing annual leave 24->18d, carryover 5->3d, sick leave 12->10d), pass rate dropped **81.8% -> 68.2% (`-13.6%`)** with 5 broken cases flagged immediately.

Each `artifacts/` folder contains:
`requirements.{json,md}` · `agent_definition.json` · `eval_set.json` · `tournament_results.json` · `scorecard.{json,md}` · `iteration_log.{json,md}` · `final_verdicts.json` · `budget.json` · `final_report.md`

Document synthesis prompts are in [`forgeai/prompts/doc_synthesis.py`](forgeai/prompts/doc_synthesis.py) and in each demo's `synthesis_prompts.md`. Regenerate the corpora with `python scripts/generate_demo_docs.py`.

---

## Free-tier cloud hosting (`app.py`)

1. **Streamlit Community Cloud:** Push this repo to GitHub -> connect at `share.streamlit.io` -> main file `app.py` -> add Secrets for an OpenAI-compatible open model (e.g. Groq `llama-3.1-8b-instant`):
   ```toml
   FORGEAI_PROVIDER = "openai_compatible"
   FORGEAI_BASE_URL = "https://api.groq.com/openai/v1"
   FORGEAI_MODEL = "llama-3.1-8b-instant"
   FORGEAI_JUDGE_MODEL = "llama-3.1-8b-instant"
   FORGEAI_API_KEY = "gsk_..."
   ```
2. **Hugging Face Spaces (Docker) / Render:** Use the included [`Dockerfile`](Dockerfile) (port `8501`) and set the same `FORGEAI_*` environment variables. All committed Demo 1 & Demo 2 scorecards, diffs, and reports load immediately even without an API key.

---

## Project layout

```
forgeai/
  cli.py                 Typer CLI (build / chat / eval / regress / compare-baseline / ui / check-llm)
  config.py              LLM + budget config (env-driven)
  llm/                   Ollama + OpenAI-compatible client, budget tracking, JSON repair
  ingestion/             PDF/CSV/TXT/MD/JSON loader, chunker, hybrid BM25 + TF-IDF retriever
  tools/                 csv_lookup, calculator (safe AST), open_meteo (keyless HTTP), current_date, registry + guard
  prompts/               All committed prompts (intake, groundability, generator, eval-gen, judge, optimizer, doc synthesis)
  pipeline/              intake, generator, eval_generator, judge, optimizer, reporter, orchestrator, regression, baseline
  runtime/agent_runner.py  Generic runner that loads ANY agent_definition.json
app.py                   Streamlit UI
demos/                   Two full demo runs + groundability fixture
scripts/                 Demo corpus generator
tests/                   Offline unit + end-to-end tests (mock LLM)
```

## Known limitations

- A 3B model judging a 3B model is noisy. The deterministic vetoes catch the worst errors, but some fact checks and tool-invocation choices still miss on multi-hop procurement calculations (`Demo 2: 59.1%`); `final_report.md` lists every failing case and root cause honestly.
- With a 6 GB laptop GPU (`qwen2.5:3b`), a full 22-case run with tournament and 3 optimization iterations takes roughly **16 minutes** (`~964–987s`). Lower `--num-evals`/`--max-iterations` or pass `--no-tournament` (or use a fast Groq/OpenRouter endpoint) for faster runs.
- Retrieval is lexical (BM25 + TF-IDF), so heavily paraphrased questions can miss. The optimizer's query expansion only partly compensates.
