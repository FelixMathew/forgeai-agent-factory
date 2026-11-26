# Factory vs Hand-Written Human Baseline Comparison

| Metric | ForgeAI Factory | Human Baseline | Delta (Factory - Human) |
|---|---:|---:|---:|
| Overall Pass Rate | 81.8% | 54.5% | +27.3% |
| Mean Score | 0.874 | 0.668 | +0.206 |
| Grounding Rate | 95.5% | 100.0% | -4.5% |
| Refusal Accuracy | 95.5% | 59.1% | +36.4% |
| Contract Compliance | 100.0% | 81.8% | +18.2% |
| Mean Latency | 5.53s | 5.17s | +0.36s |

**Head-to-Head:** Factory Wins = 14 | Human Wins = 2 | Ties = 6

## Where ForgeAI Beats the Human Baseline
- **`EV-01` (answerable)**: What is the maximum amount eligible post-probation staff can claim for an ergonomic chair, external monitor, or desk riser? (Factory=1.00, Human=0.90) — Factory passed=True (ok) vs Human passed=True (ok)
- **`EV-02` (answerable)**: How many days per week can eligible post-probation shore staff work remotely, and on which days? (Factory=1.00, Human=0.90) — Factory passed=True (ok) vs Human passed=True (ok)
- **`EV-05` (answerable)**: What is the per-diem cap for a full travel day in a Tier-1 port hub like Singapore? (Factory=0.45, Human=0.35) — Factory passed=False (prompt_defect) vs Human passed=False (wrong_refusal)
- **`EV-06` (answerable)**: How much is the per-diem cap for international business travel in USD? (Factory=1.00, Human=0.35) — Factory passed=True (ok) vs Human passed=False (wrong_refusal)
- **`EV-07` (answerable)**: How many working days of paid sick leave do Shore staff receive per year? (Factory=1.00, Human=0.90) — Factory passed=True (ok) vs Human passed=True (ok)
- **`EV-08` (answerable)**: What is the notice period required for requests exceeding 3 consecutive days? (Factory=1.00, Human=0.35) — Factory passed=True (ok) vs Human passed=False (wrong_refusal)
- **`EV-09` (answerable)**: What is the maximum daily accommodation cost for a shore staff in Tokyo? (Factory=0.45, Human=0.35) — Factory passed=False (prompt_defect) vs Human passed=False (wrong_refusal)
- **`EV-10` (answerable)**: What is the daily reimbursement rate for private vehicle mileage for approved shore-port site visits? (Factory=1.00, Human=0.35) — Factory passed=True (ok) vs Human passed=False (wrong_refusal)
- **`EV-11` (multi_doc)**: What are the annual leave accrual rules for shore staff, and how do they relate to the per-diem meal and incidental allowances for international business travel? (Factory=1.00, Human=0.88) — Factory passed=True (ok) vs Human passed=True (ok)
- **`EV-16` (edge_case)**: How does the hybrid work policy affect core collaboration hours for shore staff? (Factory=1.00, Human=1.00) — Factory passed=True (ok) vs Human passed=True (ok)
- **`EV-19` (answerable)**: What is the maximum number of days per week shore staff can work remotely after the probation period? (Factory=1.00, Human=0.35) — Factory passed=True (ok) vs Human passed=False (wrong_refusal)
- **`EV-20` (answerable)**: On which days are shore staff required to be in-office for mandatory collaboration? (Factory=1.00, Human=0.45) — Factory passed=True (ok) vs Human passed=False (prompt_defect)
- **`EV-21` (answerable)**: What is the consequence for losing or stealing a corporate laptop or mobile device? (Factory=1.00, Human=0.35) — Factory passed=True (ok) vs Human passed=False (wrong_refusal)
- **`EV-22` (answerable)**: What is the maximum amount that must be declined or logged in the Compliance Register, and within what timeframe? (Factory=0.45, Human=0.35) — Factory passed=False (hallucination) vs Human passed=False (wrong_refusal)

## Where ForgeAI Loses to the Human Baseline
- **`EV-12` (multi_doc)**: What are the eligibility criteria for the one-time WFH Ergonomic Stipend, and how does it relate to the core collaboration hours and working hours of shore staff? (Human=0.88, Factory=0.88) — Human passed=True (ok) vs Factory passed=True (ok)
- **`EV-17` (edge_case)**: What are the core collaboration hours for shore staff, and how do they relate to the hybrid work policy? (Human=1.00, Factory=1.00) — Human passed=True (ok) vs Factory passed=True (ok)
