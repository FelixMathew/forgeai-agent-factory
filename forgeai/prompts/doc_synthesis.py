"""Committed synthesis prompts used to generate realistic demo corpora (Data & Assets)."""

DEMO_1_HR_SYNTHESIS_PROMPT = """Synthesize 3 realistic, internally consistent maritime shore-staff HR policy documents (saved as PDFs):
1. `shore_leave_and_attendance_policy.pdf` — Annual leave accrual (24 days/yr, carryover cap 5 days until March 31), sick leave (12 days paid, medical certificate required after 2 consecutive days), parental leave (16 weeks primary, 4 weeks secondary), bereavement leave (5 days immediate family), public holidays & shore working hours (09:00-17:30 Mon-Fri, core hours 10:00-15:00), notice rules (14 days notice for >3 consecutive days annual leave).
2. `travel_and_expense_reimbursement_policy.pdf` — Domestic & international per-diem rates ($65/day domestic, $95/day international), hotel caps ($180/night tier-1 port cities, $135/night standard), economy flights <6 hrs / premium economy >=6 hrs with VP approval, mileage allowance ($0.58/km), receipt threshold ($25+ requires itemized receipt), 30-day submission window, non-reimbursable items (alcohol, personal upgrades, traffic fines).
3. `shore_conduct_hybrid_and_it_policy.pdf` — Hybrid work eligibility (post-90-day probation, up to 2 remote days/week Tues-Thurs core collaboration, $450 one-time WFH ergonomic stipend with manager sign-off), IT security rules (MFA mandatory, no personal USBs, 24-hr laptop loss reporting to SecOps), conflict of interest & outside employment disclosure, and interactions with leave (cannot combine WFH stipend with travel per-diem; probationary staff cannot take unaccrued paid annual leave without HR Director exception).

Cross-document linkages to include intentionally for multi-doc QA tests:
- Probation period (90 days) governs BOTH hybrid work eligibility AND paid annual leave borrowing rules.
- Travel & Expense policy links to Leave policy regarding combining weekend personal travel with business trips (annual leave must cover personal extension days, no per-diem on leave days).
- WFH stipend ($450) and expense submission deadline (30 days via Expensify portal) cross-reference IT asset rules."""

DEMO_2_PROCUREMENT_SYNTHESIS_PROMPT = """Synthesize a realistic ship-spares procurement corpus combining structured tabular data + supplier contract PDFs:
1. `spares_catalogue.csv` — 20 realistic maritime spare parts with columns:
   `part_id, part_name, category, supplier, unit_price_usd, stock_qty, min_order_qty, lead_time_days, critical_spares, vessel_class`
   Covering main engine injectors, turbocharger seals, fuel purifier gaskets, ballast water UV lamps, bilge separator filters, hydraulic steering valves, radar magnetrons, emergency fire pump impellers.
2. `nordic_marine_propulsion_terms.pdf` — Supplier master contract & technical sheet for Nordic Marine Propulsion:
   - Volume discount tiers: 5% off orders >= $5,000; 10% off orders >= $15,000.
   - Express air-freight surcharge (+12% of subtotal, cuts lead time by 50%, minimum 2 days).
   - Warranty: 18 months from commissioning or 24 months from delivery; excludes improper fuel sulfur >0.5% damage.
   - Payment terms: Net 45 days; 1.5%/month late fee; cancellation fee 15% after PO confirmation for custom/critical parts.
   - Class certification: DNV/Lloyd's Type Approval certificates included free for critical spares; $120 fee for non-critical certificate requests.
3. `triton_auxiliary_systems_spec.pdf` — Supplier contract & compliance sheet for Triton Auxiliary Systems:
   - Volume discount: 4% off for quantities >= 10 units of any single SKU; 8% off orders >= $10,000.
   - Hazmat / Cold-chain handling fee: $85 flat fee per shipment containing UV lamps or chemical dosing membranes.
   - Warranty: 12 months standard, extended to 24 months if installed by Triton-certified technician.
   - Minimum order penalty: $150 small-order fee if total PO value < $1,000.
   - Payment terms: Net 30 days; returns accepted within 21 days with 10% restocking fee (unopened OEM seal).

Cross-document linkages to include intentionally for multi-doc + tool QA tests:
- Total landed cost of ordering X units of a specific `part_id` from `spares_catalogue.csv` requires `csv_lookup` (unit_price_usd, min_order_qty, supplier, critical_spares) + supplier PDF rules (volume discount tier, small-order fee, hazmat fee, certification fee) + `calculator`!"""
