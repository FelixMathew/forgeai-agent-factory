# Demo 2 Document Synthesis Prompt

```
Synthesize a realistic ship-spares procurement corpus combining structured tabular data + supplier contract PDFs:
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
- Total landed cost of ordering X units of a specific `part_id` from `spares_catalogue.csv` requires `csv_lookup` (unit_price_usd, min_order_qty, supplier, critical_spares) + supplier PDF rules (volume discount tier, small-order fee, hazmat fee, certification fee) + `calculator`!
```
