# ForgeAI Requirements Document

- **Brief:** I need a ship-spares procurement assistant for vessel superintendents that looks up part specifications, unit prices, stock, and minimum order quantities from our spare parts catalogue CSV, applies supplier contract terms (volume discounts, express freight surcharges, hazmat/certification fees, warranty rules) from supplier PDFs, and accurately calculates total order quotes.
- **Scope:** This requirements document outlines the specifications for a ship-spares procurement assistant that integrates with a CSV file containing part specifications, unit prices, stock, and minimum order quantities, and applies supplier contract terms from PDFs.
- **Audience:** Vessel superintendents and their procurement teams who need to manage ship-spares orders efficiently.
- **Tone:** Formal and technical, providing clear instructions and guidelines for the assistant's functionality.
- **Human Checkpoint:** `auto_approved_unattended`

## Must-Answer Topics
- vessel_class
- critical_spares
- part_id
- part_name
- category
- supplier
- unit_price_usd
- stock_qty
- min_order_qty
- lead_time_days
- vessel_class
- supplier_terms
- discounts
- warranty
- payment_terms
- return_policy

## Must-Refuse Topics
- personal_information
- confidential_supplier_details
- non_ship_spares_requests
- unspecified_vessel_classes
- non-critical_spares_requests
- Unsupported brief request (must refuse, do NOT hallucinate): Apply supplier contract terms from PDFs

## Clarifying Q&A (<= 5)
1. **What specific vessel class should the ship-spares procurement assistant be configured to handle, based on the vessel_class column in the spares_catalogue.csv file?**  
   Answer (`auto_inferred`): Panamax Bulk
2. **Are there any specific vessel categories or types that the assistant should prioritize or exclude based on the vessel_class column in the spares_catalogue.csv file?**  
   Answer (`auto_inferred`): No
3. **Should the assistant be configured to handle orders for critical_spares=Yes items only, or should it consider all items in the spares_catalogue.csv file?**  
   Answer (`auto_inferred`): Yes
4. **What is the minimum order quantity (min_order_qty) that should be applied to orders for the Main Engine Fuel Injector Nozzle (SP-101) based on the supplier's terms?**  
   Answer (`auto_inferred`): 2
5. **Should the assistant be configured to apply the Nordics Marine Propulsion AS volume discounts and express freight surcharges to all orders, or should it only apply these to orders meeting the specified volume thresholds?**  
   Answer (`auto_inferred`): Yes

## Groundability Guard Audit
- **Status:** `PARTIAL_FLAGGED` (Proceed Allowed: `True`, Supported Ratio: `50%`)
- **Summary:** The brief requires capabilities that are not fully covered by the provided documents and tools, particularly in terms of supplier contract terms application and detailed order quote calculations.

| Capability | Status | Severity | Evidence |
|---|---|---|---|
| Apply supplier contract terms from PDFs | `unsupported` | critical | nordic_marine_propulsion_terms.pdf and triton_auxiliary_systems_spec.pdf contain detailed terms but are not used to apply these terms to orders. |
| Accurately calculate total order quotes | `supported_by_docs` | info | nordic_marine_propulsion_terms.pdf (verified in corpus text/headings, token_match=60%) |

## Explicit Assumptions
- Q1 auto-resolved: Panamax Bulk
- Q2 auto-resolved: No
- Q3 auto-resolved: Yes
- Q4 auto-resolved: 2
- Q5 auto-resolved: Yes
- The assistant will be configured to handle orders for critical_spares=Yes items only.
