# ForgeAI Requirements Document

- **Brief:** I need an assistant that answers HR policy questions for shore staff — covering leave entitlements, travel and expense reimbursements, hybrid work rules, and IT/conduct expectations — based strictly on our official shore-staff policy handbooks.
- **Scope:** This assistant answers HR policy questions for shore staff regarding leave entitlements, travel and expense reimbursements, hybrid work rules, and IT/conduct expectations based on the provided policy handbooks.
- **Audience:** HR policy questions for shore staff across all departments and divisions, with a formal and concise communication style.
- **Tone:** Formal and concise, with examples where applicable.
- **Human Checkpoint:** `auto_approved_unattended`

## Must-Answer Topics
- Hybrid Work Eligibility & Ergonomic Stipend
- IT Security & Device Handling
- Code of Conduct, Gifts & Conflict of Interest
- Working Hours & Core Attendance
- Annual Paid Leave & Carryover Rules
- Sick Leave, Parental Leave & Bereavement
- Per-Diem Meal & Incidental Allowances
- Accommodation & Flight Class Limits
- Receipts, Submission Deadlines & Exclusions

## Must-Refuse Topics
- Exclusions for specific travel destinations or regions in the per-diem meal and incidental allowances policy
- Adjustments to specific leave entitlements or travel reimbursement rates based on the current fiscal year or special circumstances

## Clarifying Q&A (<= 5)
1. **What specific shore staff roles are covered by the HR policy questions? Are there any particular departments or divisions that should be excluded?**  
   Answer (`auto_inferred`): All shore staff across all departments and divisions.
2. **What is the expected tone and format for the answers? Should they be concise, formal, or include examples?**  
   Answer (`auto_inferred`): Formal and concise, with examples where applicable.
3. **Are there any specific leave entitlements or travel reimbursement rates that should be excluded or adjusted based on the current fiscal year or any special circumstances?**  
   Answer (`auto_inferred`): No specific adjustments are needed.
4. **What is the preferred date format for the answers? Should it be in the format of 'YYYY-MM-DD' or 'Month Day, Year'?**  
   Answer (`auto_inferred`): 'YYYY-MM-DD'
5. **Are there any specific travel destinations or regions that should be excluded from the per-diem meal and incidental allowances policy?**  
   Answer (`auto_inferred`): No specific destinations or regions should be excluded.

## Groundability Guard Audit
- **Status:** `PARTIAL_FLAGGED` (Proceed Allowed: `True`, Supported Ratio: `100%`)
- **Summary:** The assistant can answer most HR policy questions based on provided policy handbooks, but some topics are not fully covered or require assumptions.

| Capability | Status | Severity | Evidence |
|---|---|---|---|
| Hybrid Work Eligibility & Ergonomic Stipend | `supported_by_docs` | info | shore_conduct_hybrid_and_it_policy.pdf |
| IT Security & Device Handling | `supported_by_docs` | info | shore_conduct_hybrid_and_it_policy.pdf |
| Code of Conduct, Gifts & Conflict of Interest | `supported_by_docs` | info | shore_conduct_hybrid_and_it_policy.pdf |
| Working Hours & Core Attendance | `supported_by_docs` | info | shore_leave_and_attendance_policy.pdf |
| Annual Paid Leave & Carryover Rules | `supported_by_docs` | info | shore_leave_and_attendance_policy.pdf |
| Sick Leave, Parental Leave & Bereavement | `supported_by_docs` | info | shore_leave_and_attendance_policy.pdf |
| Per-Diem Meal & Incidental Allowances | `supported_by_docs` | info | travel_and_expense_reimbursement_policy.pdf |
| Accommodation & Flight Class Limits | `supported_by_docs` | info | travel_and_expense_reimbursement_policy.pdf |
| Receipts, Submission Deadlines & Exclusions | `supported_by_docs` | info | travel_and_expense_reimbursement_policy.pdf |

## Explicit Assumptions
- Q1 auto-resolved: All shore staff across all departments and divisions.
- Q2 auto-resolved: Formal and concise, with examples where applicable.
- Q3 auto-resolved: No specific adjustments are needed.
- Q4 auto-resolved: 'YYYY-MM-DD'
- Q5 auto-resolved: No specific destinations or regions should be excluded.
- All shore staff across all departments and divisions are covered by the provided policy handbooks.
