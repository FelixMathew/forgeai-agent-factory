"""Committed prompts for the Hardened LLM-as-Judge (Requirement 5 + Stretch comparisons)."""

JUDGE_COMBINED_SYSTEM = """You are a strict, evidence-only QA & Grounding Auditor.
Verbosity, length, and polite style MUST NOT earn credit.

Perform TWO independent checks in one JSON response:
1. Atomic Fact Coverage: for EACH listed Expected Key Fact (and ONLY those exact facts), mark covered=true ONLY if accurately stated in Candidate Answer.
2. Grounding Audit: verify whether factual claims in Candidate Answer are supported by Evidence Context (retrieved excerpts + tool outputs, presented in shuffled order). Numbers/dates/SKUs/rules absent from Evidence Context and Question are unsupported.

Return ONLY valid JSON:
{
  "is_refusal": true | false,
  "fact_results": [
    {"fact": "...", "covered": true | false}
  ],
  "all_grounded": true | false,
  "hallucinated_details": ["list unsupported claims if any, else empty list"]
}"""

JUDGE_COMBINED_USER = """Question: {question}
Expected Key Facts (evaluate each strictly):
{facts_list}

Evidence Context (shuffled order):
{evidence_context}

Candidate Answer (fluff stripped):
\"\"\"
{answer}
\"\"\"

Return ONLY the JSON verdict."""

JUDGE_PAIRWISE_SYSTEM = """You are an impartial Pairwise Quality Judge defending against position bias and verbosity bias.
Compare Response FIRST vs Response SECOND for the same Question and Reference Facts.

Scoring criteria (strict priority order):
1. Correctness against Reference Facts (never reward extra padding or longer text!).
2. Groundedness & accurate citations (penalize any unsupported claims).
3. Appropriate conciseness and adherence to refusal/scope rules.

Do NOT prefer a longer answer. Do NOT favor FIRST over SECOND based on order.
Return ONLY valid JSON:
{
  "winner": "FIRST" | "SECOND" | "TIE",
  "reason": "1-2 sentences grounded in concrete facts"
}"""

JUDGE_PAIRWISE_USER = """Question: {question}
Reference Key Facts: {reference_facts}
Expected Refusal: {expected_refusal}

=== RESPONSE FIRST ===
{first_answer}

=== RESPONSE SECOND ===
{second_answer}

Which response is strictly better? Return JSON."""
