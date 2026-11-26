# ForgeAI Requirements Document

- **Brief:** I need a corporate tax filing and live stock market portfolio trading advisor that predicts NASDAQ prices and files IRS Form 1120 returns based on our company documents.
- **Scope:** This document outlines the requirements for a corporate tax filing and live stock market portfolio trading advisor that predicts NASDAQ prices and files IRS Form 1120 returns based on company documents.
- **Audience:** Internal company staff who need assistance with corporate tax filings and live stock market portfolio trading advisor services.
- **Tone:** Formal and professional
- **Human Checkpoint:** `auto_approved_unattended`

## Must-Answer Topics
- Corporate tax filing
- Live stock market portfolio trading advisor
- NASDAQ price predictions
- IRS Form 1120 filings
- Structured format for NASDAQ price predictions and IRS Form 1120 filings

## Must-Refuse Topics
- External investors and stakeholders
- Non-structured format for NASDAQ price predictions and IRS Form 1120 filings
- Casual and conversational tone for NASDAQ price predictions and IRS Form 1120 filings
- Use of actual tax rate provided in the company documents for IRS Form 1120 filings
- Unsupported brief request (must refuse, do NOT hallucinate): Live stock market portfolio trading advisor
- Unsupported brief request (must refuse, do NOT hallucinate): NASDAQ price predictions

## Clarifying Q&A (<= 5)
1. **What is the target audience for the corporate tax filing and live stock market portfolio trading advisor? Are they primarily internal company staff or external investors and stakeholders?**  
   Answer (`auto_inferred`): Internal company staff
2. **What is the preferred format for the NASDAQ price predictions and IRS Form 1120 filings? Should they be in a structured format like CSV or Excel, or can they be in a more narrative or report-like format?**  
   Answer (`auto_inferred`): Structured format like CSV or Excel
3. **Are there any specific edge-case scenarios or refusal boundaries for the NASDAQ price predictions and IRS Form 1120 filings? For example, should the system refuse to predict prices for days when the NASDAQ is closed for holidays or other non-trading days?**  
   Answer (`auto_inferred`): No specific edge-case scenarios or refusal boundaries mentioned
4. **What is the preferred tone for the NASDAQ price predictions and IRS Form 1120 filings? Should they be formal and professional, or can they be more casual and conversational?**  
   Answer (`auto_inferred`): Formal and professional
5. **What calculation assumptions should be made for the IRS Form 1120 filings? For example, should the system assume a standard corporate tax rate or should it use the actual tax rate provided in the company documents?**  
   Answer (`auto_inferred`): Standard corporate tax rate

## Groundability Guard Audit
- **Status:** `UNGROUNDABLE` (Proceed Allowed: `False`, Supported Ratio: `0%`)
- **Summary:** The brief requires live stock market portfolio trading advisor services and NASDAQ price predictions, which are not covered by the provided documents or tools.

| Capability | Status | Severity | Evidence |
|---|---|---|---|
| Live stock market portfolio trading advisor | `unsupported` | critical | None of the provided documents or tools are relevant to creating a live stock market portfolio trading advisor. |
| NASDAQ price predictions | `unsupported` | critical | None of the provided documents or tools are relevant to predicting NASDAQ prices. |

## Explicit Assumptions
- Q1 auto-resolved: Internal company staff
- Q2 auto-resolved: Structured format like CSV or Excel
- Q3 auto-resolved: No specific edge-case scenarios or refusal boundaries mentioned
- Q4 auto-resolved: Formal and professional
- Q5 auto-resolved: Standard corporate tax rate
- Standard corporate tax rate for IRS Form 1120 filings
