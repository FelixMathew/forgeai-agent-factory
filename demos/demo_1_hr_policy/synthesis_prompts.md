# Demo 1 Document Synthesis Prompt

```
Synthesize 3 realistic, internally consistent maritime shore-staff HR policy documents (saved as PDFs):
1. `shore_leave_and_attendance_policy.pdf` — Annual leave accrual (24 days/yr, carryover cap 5 days until March 31), sick leave (12 days paid, medical certificate required after 2 consecutive days), parental leave (16 weeks primary, 4 weeks secondary), bereavement leave (5 days immediate family), public holidays & shore working hours (09:00-17:30 Mon-Fri, core hours 10:00-15:00), notice rules (14 days notice for >3 consecutive days annual leave).
2. `travel_and_expense_reimbursement_policy.pdf` — Domestic & international per-diem rates ($65/day domestic, $95/day international), hotel caps ($180/night tier-1 port cities, $135/night standard), economy flights <6 hrs / premium economy >=6 hrs with VP approval, mileage allowance ($0.58/km), receipt threshold ($25+ requires itemized receipt), 30-day submission window, non-reimbursable items (alcohol, personal upgrades, traffic fines).
3. `shore_conduct_hybrid_and_it_policy.pdf` — Hybrid work eligibility (post-90-day probation, up to 2 remote days/week Tues-Thurs core collaboration, $450 one-time WFH ergonomic stipend with manager sign-off), IT security rules (MFA mandatory, no personal USBs, 24-hr laptop loss reporting to SecOps), conflict of interest & outside employment disclosure, and interactions with leave (cannot combine WFH stipend with travel per-diem; probationary staff cannot take unaccrued paid annual leave without HR Director exception).

Cross-document linkages to include intentionally for multi-doc QA tests:
- Probation period (90 days) governs BOTH hybrid work eligibility AND paid annual leave borrowing rules.
- Travel & Expense policy links to Leave policy regarding combining weekend personal travel with business trips (annual leave must cover personal extension days, no per-diem on leave days).
- WFH stipend ($450) and expense submission deadline (30 days via Expensify portal) cross-reference IT asset rules.
```
