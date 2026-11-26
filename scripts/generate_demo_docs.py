"""Generate realistic, internally consistent demo document suites (PDFs + CSV) with committed prompts."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
from fpdf import FPDF

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from forgeai.prompts.doc_synthesis import (  # noqa: E402
    DEMO_1_HR_SYNTHESIS_PROMPT,
    DEMO_2_PROCUREMENT_SYNTHESIS_PROMPT,
)


def _write_pdf(path: Path, title: str, subtitle: str, sections: list[tuple[str, list[str]]]) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(pdf.epw, 8, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "I", 10)
    pdf.multi_cell(pdf.epw, 6, subtitle, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    for heading, paragraphs in sections:
        pdf.set_font("Helvetica", "B", 12)
        pdf.multi_cell(pdf.epw, 7, heading, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        for p in paragraphs:
            pdf.multi_cell(pdf.epw, 5.5, p, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1.5)
        pdf.ln(2)

    path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(path))


def build_demo_1_hr_policy() -> Path:
    base = PROJECT_ROOT / "demos" / "demo_1_hr_policy"
    docs = base / "docs"
    docs.mkdir(parents=True, exist_ok=True)

    (base / "brief.txt").write_text(
        "I need an assistant that answers HR policy questions for shore staff — covering leave entitlements, "
        "travel and expense reimbursements, hybrid work rules, and IT/conduct expectations — based strictly on "
        "our official shore-staff policy handbooks.",
        encoding="utf-8",
    )
    (base / "synthesis_prompts.md").write_text(
        "# Demo 1 Document Synthesis Prompt\n\n```\n" + DEMO_1_HR_SYNTHESIS_PROMPT + "\n```\n",
        encoding="utf-8",
    )

    # Doc 1: Shore Leave & Attendance Policy
    _write_pdf(
        docs / "shore_leave_and_attendance_policy.pdf",
        "Meridian Maritime Group - Shore Staff Leave & Attendance Policy",
        "Document ID: HR-POL-01 | Effective Date: 1 January 2026 | Applies to: Full-time Shore Staff",
        [
            (
                "1. Working Hours & Core Attendance",
                [
                    "Standard shore-office working hours are 09:00 to 17:30 local time, Monday through Friday (37.5 net working hours per week excluding a 60-minute lunch break).",
                    "Core collaboration hours are 10:00 to 15:00 local time. All shore staff, including those on approved hybrid remote days, must remain reachable on Microsoft Teams and corporate email during core hours.",
                ],
            ),
            (
                "2. Annual Paid Leave & Carryover Rules",
                [
                    "Full-time shore staff accrue 24 working days of paid annual leave per calendar year (2.0 days per completed month of service).",
                    "Up to 5 unused annual leave days may be carried over into the next calendar year, provided they are utilized before March 31. Unused carried-over days expire automatically on April 1 without cash payout.",
                    "Notice period: requests for 1 to 3 consecutive days require at least 5 calendar days advance manager approval in Workday. Requests exceeding 3 consecutive days require at least 14 calendar days advance approval.",
                    "Probationary Restriction: employees within their initial 90-day probation period may not borrow or take unaccrued paid annual leave unless an exception is co-signed by the HR Director.",
                ],
            ),
            (
                "3. Sick Leave, Parental Leave & Bereavement",
                [
                    "Shore staff receive 12 working days of paid sick leave per year. Absences exceeding 2 consecutive working days require a licensed physician's medical certificate uploaded to Workday within 48 hours of return.",
                    "Parental Leave: primary caregivers receive 16 weeks of 100% paid parental leave; secondary caregivers receive 4 weeks of paid leave, usable within 12 months of birth or adoption.",
                    "Bereavement Leave: up to 5 paid working days for the loss of an immediate family member (spouse, partner, child, parent, sibling, or grandparent).",
                    "Personal Travel Extensions on Business Trips: when combining personal weekend or leisure extensions with approved business travel, annual leave must be logged for every non-business weekday, and zero travel per-diem is payable on personal leave days (see Travel & Expense Policy HR-POL-02).",
                ],
            ),
        ],
    )

    # Doc 2: Travel & Expense Reimbursement Policy
    _write_pdf(
        docs / "travel_and_expense_reimbursement_policy.pdf",
        "Meridian Maritime Group - Shore Travel & Expense Reimbursement Policy",
        "Document ID: HR-POL-02 | Effective Date: 1 January 2026 | Applies to: Shore Operations & Office Staff",
        [
            (
                "1. Per-Diem Meal & Incidental Allowances",
                [
                    "Domestic business travel (same country as home office): flat meal & incidental per-diem cap of $65 USD per full travel day ($32.50 for departure/return half-days).",
                    "International business travel: flat per-diem cap of $95 USD per full travel day. Per-diem covers meals, non-alcoholic beverages, and local tips; it is NOT paid on personal annual leave days attached to a trip (cross-reference Leave Policy HR-POL-01).",
                ],
            ),
            (
                "2. Accommodation & Flight Class Limits",
                [
                    "Hotel nightly caps (excluding taxes): up to $180 USD per night in Tier-1 port hubs (Singapore, Rotterdam, London, Tokyo, Houston, Oslo) and up to $135 USD per night in all other cities.",
                    "Air travel: Economy class is mandatory for all flights under 6 hours scheduled duration. Premium Economy is permitted for flights of 6 hours or longer only with written VP pre-approval.",
                    "Private vehicle mileage reimbursement for approved shore-port site visits is $0.58 USD per kilometer, excluding routine daily commuting.",
                ],
            ),
            (
                "3. Receipts, Submission Deadlines & Exclusions",
                [
                    "Itemized receipts are mandatory for every expense of $25 USD or more. Credit card summary slips alone are rejected.",
                    "All expense claims must be submitted in the Expensify portal within 30 calendar days of trip completion. Claims submitted past 30 days require CFO Controller sign-off and may be forfeited after 60 days.",
                    "Non-reimbursable items: alcoholic beverages, hotel minibar charges, airline seat upgrades without medical accommodation, traffic/parking fines, and personal entertainment.",
                    "WFH ergonomic stipend claims ($450 one-time allowance under Policy HR-POL-03) must also be submitted through Expensify within 30 days of purchase and cannot be combined with travel per-diem on the same calendar day.",
                ],
            ),
        ],
    )

    # Doc 3: Shore Conduct, Hybrid Work & IT Security Policy
    _write_pdf(
        docs / "shore_conduct_hybrid_and_it_policy.pdf",
        "Meridian Maritime Group - Hybrid Work, Conduct & IT Security Policy",
        "Document ID: HR-POL-03 | Effective Date: 1 January 2026 | Applies to: All Shore Staff",
        [
            (
                "1. Hybrid Work Eligibility & Ergonomic Stipend",
                [
                    "Hybrid work eligibility begins ONLY after successful completion of the 90-day probation period (consistent with Probationary Leave restrictions in HR-POL-01). Probationary staff must work on-site 5 days per week.",
                    "Eligible post-probation shore staff may work remotely up to 2 days per week (Mondays and Fridays only). Tuesdays, Wednesdays, and Thursdays are mandatory in-office collaboration days.",
                    "One-time WFH Ergonomic Stipend: eligible post-probation staff may claim up to $450 USD once every 36 months for an ergonomic chair, external monitor, or desk riser with line-manager pre-approval, submitted via Expensify within 30 days of purchase (HR-POL-02).",
                ],
            ),
            (
                "2. IT Security & Device Handling",
                [
                    "Hardware security keys or app-based Multi-Factor Authentication (MFA) are mandatory for all corporate SSO, Workday, and Expensify logins.",
                    "Personal USB flash drives and unapproved cloud file-sharing accounts (e.g., personal Google Drive, Dropbox) are strictly prohibited on corporate laptops.",
                    "Lost or stolen corporate laptops or mobile devices must be reported to Maritime SecOps within 24 hours by emailing secops@meridian-maritime.example or calling the 24/7 duty desk.",
                ],
            ),
            (
                "3. Code of Conduct, Gifts & Conflict of Interest",
                [
                    "Gifts & Hospitality: shore staff must never accept cash or cash equivalents. Nominal vendor gifts or business meals exceeding $50 USD must be declined or logged in the Compliance Register within 5 business days.",
                    "Outside Employment: secondary employment or paid advisory roles in maritime shipping, freight, or competing logistics firms require prior written disclosure to HR and Legal Compliance.",
                ],
            ),
        ],
    )

    # Hand-written Human Baseline Agent JSON (for Stretch Goal: Factory vs Human Baseline)
    human_baseline = {
        "agent_id": "human-baseline-hr-v1",
        "name": "Human Hand-Crafted Shore HR Assistant",
        "version": "1.0-manual",
        "brief": (base / "brief.txt").read_text(encoding="utf-8").strip(),
        "system_prompt": (
            "You are a helpful HR assistant for Meridian Maritime shore staff. "
            "Answer employee policy questions politely and clearly using the provided policy PDFs. "
            "Cite the document name where possible. If a question is unrelated to HR policy, politely decline."
        ),
        "retrieval_config": {
            "chunk_size": 800,
            "chunk_overlap": 80,
            "chunk_strategy": "fixed_chars",
            "top_k": 3,
            "hybrid_alpha": 0.7,
            "score_threshold": 0.05,
            "query_expansion": False,
            "csv_row_group_size": 10,
        },
        "tools": [],
        "tool_audit": [],
        "output_contract": {
            "format": "structured_markdown",
            "require_citations": True,
            "require_explicit_refusal": True,
            "refusal_phrase": "I cannot answer this based on the provided documents and authorized tools.",
            "required_sections": ["Answer", "Sources"],
            "max_words": 350,
            "forbidden_behaviors": ["Do not fabricate HR rules."],
        },
        "temperature": 0.2,
        "max_tool_steps": 2,
        "docs_dir": str(docs),
        "prompt_strategy_name": "human_handcrafted",
    }
    import json
    (base / "human_baseline_agent.json").write_text(json.dumps(human_baseline, indent=2), encoding="utf-8")

    return base


def build_demo_2_ship_spares() -> Path:
    base = PROJECT_ROOT / "demos" / "demo_2_ship_spares"
    docs = base / "docs"
    docs.mkdir(parents=True, exist_ok=True)

    (base / "brief.txt").write_text(
        "I need a ship-spares procurement assistant for vessel superintendents that looks up part specifications, "
        "unit prices, stock, and minimum order quantities from our spare parts catalogue CSV, applies supplier "
        "contract terms (volume discounts, express freight surcharges, hazmat/certification fees, warranty rules) "
        "from supplier PDFs, and accurately calculates total order quotes.",
        encoding="utf-8",
    )
    (base / "synthesis_prompts.md").write_text(
        "# Demo 2 Document Synthesis Prompt\n\n```\n" + DEMO_2_PROCUREMENT_SYNTHESIS_PROMPT + "\n```\n",
        encoding="utf-8",
    )

    rows = [
        ("SP-101", "Main Engine Fuel Injector Nozzle", "Propulsion", "Nordic Marine Propulsion", 1450.00, 18, 2, 10, "Yes", "Panamax Bulk"),
        ("SP-102", "Turbocharger Labyrinth Seal Kit", "Propulsion", "Nordic Marine Propulsion", 890.00, 12, 2, 14, "Yes", "Panamax Bulk"),
        ("SP-103", "Cylinder Liner O-Ring Set", "Propulsion", "Nordic Marine Propulsion", 240.00, 45, 5, 7, "No", "All Classes"),
        ("SP-104", "High-Pressure Fuel Pump Plunger", "Propulsion", "Nordic Marine Propulsion", 2150.00, 6, 1, 16, "Yes", "VLCC Tanker"),
        ("SP-105", "Exhaust Valve Spindle Assembly", "Propulsion", "Nordic Marine Propulsion", 3200.00, 4, 1, 20, "Yes", "VLCC Tanker"),
        ("SP-106", "Crankcase Oil Mist Detector Sensor", "Propulsion", "Nordic Marine Propulsion", 1780.00, 9, 1, 12, "Yes", "Container 8000TEU"),
        ("SP-107", "Main Bearing Shell Pair", "Propulsion", "Nordic Marine Propulsion", 2650.00, 5, 2, 18, "Yes", "Panamax Bulk"),
        ("SP-108", "Scavenge Air Cooler Gasket Pack", "Propulsion", "Nordic Marine Propulsion", 410.00, 22, 4, 8, "No", "All Classes"),
        ("SP-201", "Ballast Water UV Reactor Lamp", "Auxiliary", "Triton Auxiliary Systems", 620.00, 30, 4, 6, "Yes", "All Classes"),
        ("SP-202", "Oily Water Separator Coalescer Filter", "Auxiliary", "Triton Auxiliary Systems", 185.00, 60, 6, 5, "No", "All Classes"),
        ("SP-203", "Hydraulic Steering Gear Solenoid Valve", "Deck & Steering", "Triton Auxiliary Systems", 940.00, 11, 2, 9, "Yes", "Container 8000TEU"),
        ("SP-204", "Emergency Fire Pump Bronze Impeller", "Safety", "Triton Auxiliary Systems", 1280.00, 7, 1, 12, "Yes", "All Classes"),
        ("SP-205", "RO Desalination Dosing Membrane", "Auxiliary", "Triton Auxiliary Systems", 540.00, 16, 2, 8, "No", "VLCC Tanker"),
        ("SP-206", "Bilge Alarm Optical Sensor Probe", "Safety", "Triton Auxiliary Systems", 730.00, 14, 2, 7, "Yes", "All Classes"),
        ("SP-207", "Freshwater Hydrophore Pressure Switch", "Auxiliary", "Triton Auxiliary Systems", 160.00, 40, 5, 4, "No", "All Classes"),
        ("SP-208", "Stern Tube Aft Seal Lip Ring", "Propulsion", "Nordic Marine Propulsion", 1950.00, 8, 1, 15, "Yes", "Container 8000TEU"),
        ("SP-209", "Inert Gas Deck Water Seal Valve", "Safety", "Triton Auxiliary Systems", 2400.00, 3, 1, 14, "Yes", "VLCC Tanker"),
        ("SP-210", "Fuel Oil Purifier Bowl Disc Stack", "Propulsion", "Nordic Marine Propulsion", 1620.00, 10, 2, 11, "Yes", "Panamax Bulk"),
    ]
    df = pd.DataFrame(
        rows,
        columns=[
            "part_id",
            "part_name",
            "category",
            "supplier",
            "unit_price_usd",
            "stock_qty",
            "min_order_qty",
            "lead_time_days",
            "critical_spares",
            "vessel_class",
        ],
    )
    df.to_csv(docs / "spares_catalogue.csv", index=False)

    _write_pdf(
        docs / "nordic_marine_propulsion_terms.pdf",
        "Nordic Marine Propulsion AS - Master Supply & Warranty Terms",
        "Supplier Code: NMP-2026 | Applies to all 'Nordic Marine Propulsion' SKUs in spares_catalogue.csv",
        [
            (
                "1. Volume Discounts & Express Freight",
                [
                    "Volume Discount Tiers (calculated on gross subtotal before freight/fees): Orders with subtotal >= $5,000 USD receive a 5% volume discount. Orders with subtotal >= $15,000 USD receive a 10% volume discount.",
                    "Express Air-Freight Option: Available upon request for an additional 12% surcharge on the post-discount subtotal; reduces catalogue lead_time_days by 50% (rounded up, minimum 2 days).",
                ],
            ),
            (
                "2. Warranty & Fuel Compliance Exclusions",
                [
                    "Standard Warranty: 18 months from vessel commissioning or 24 months from port warehouse delivery, whichever comes first.",
                    "Warranty Void Conditions: Damage resulting from operating main engines with fuel sulfur content exceeding 0.50% m/m without an approved exhaust scrubber voids nozzle, plunger, and spindle warranties.",
                ],
            ),
            (
                "3. Payment, Cancellation & Class Certification Fees",
                [
                    "Payment Terms: Net 45 calendar days from Bill of Lading date. Overdue balances accrue a 1.5% monthly late fee.",
                    "Order Cancellation: 15% cancellation fee applies after Purchase Order confirmation on all critical_spares=Yes propulsion items.",
                    "Classification Certificates (DNV / Lloyd's Register Type Approval): Provided free of charge ($0) for critical_spares=Yes items; $120 USD flat fee per certificate for non-critical items (critical_spares=No).",
                ],
            ),
        ],
    )

    _write_pdf(
        docs / "triton_auxiliary_systems_spec.pdf",
        "Triton Auxiliary Systems Ltd. - Commercial Terms & Compliance Sheet",
        "Supplier Code: TAS-2026 | Applies to all 'Triton Auxiliary Systems' SKUs in spares_catalogue.csv",
        [
            (
                "1. Discounts, Small-Order Penalty & Handling Fees",
                [
                    "Quantity & Value Discounts: 4% discount when ordering >= 10 units of any single SKU, OR 8% discount when total gross order subtotal >= $10,000 USD (highest single tier applies; discounts do not stack).",
                    "Small-Order Handling Penalty: Any Purchase Order with gross subtotal strictly under $1,000 USD incurs a mandatory $150 USD small-order fee.",
                    "Hazmat / Fragile Cold-Chain Fee: A flat $85 USD handling fee applies once per shipment containing UV lamps (e.g., SP-201) or desalination dosing membranes (e.g., SP-205).",
                ],
            ),
            (
                "2. Warranty & Certified Installation Extension",
                [
                    "Base Warranty: 12 months from delivery date on all auxiliary, steering, and safety components.",
                    "Extended Warranty: Automatically extended to 24 months if commissioning is signed off by a Triton-certified field technician.",
                ],
            ),
            (
                "3. Payment Terms & Return Merchandise Rules",
                [
                    "Payment Terms: Net 30 calendar days from invoice date.",
                    "Return Policy: Unused items with unbroken OEM factory seals may be returned within 21 calendar days of delivery subject to a 10% restocking fee.",
                ],
            ),
        ],
    )

    return base


def build_demo_3_ungroundable_fixture() -> Path:
    """Small fixture proving Groundability Guard blocks completely unsupported briefs."""
    base = PROJECT_ROOT / "demos" / "demo_3_ungroundable_test"
    docs = base / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (base / "brief.txt").write_text(
        "I need a corporate tax filing and live stock market portfolio trading advisor that predicts NASDAQ prices "
        "and files IRS Form 1120 returns based on our company documents.",
        encoding="utf-8",
    )
    _write_pdf(
        docs / "office_plant_watering_guide.pdf",
        "GreenDesk Office Plant Care Guide",
        "Facility Note FAC-09",
        [
            (
                "Watering Schedule",
                [
                    "Peace lilies and pothos plants on Floor 3 should be watered every Tuesday and Friday with 150ml of filtered water.",
                    "Keep succulents away from air conditioning vents.",
                ],
            )
        ],
    )
    return base


def build_demo_1_regression_update() -> Path:
    """Create a modified HR policy folder (docs_v2) for Stretch Goal Regression Mode."""
    import shutil

    src_docs = PROJECT_ROOT / "demos" / "demo_1_hr_policy" / "docs"
    v2_docs = PROJECT_ROOT / "demos" / "demo_1_hr_policy" / "docs_v2_policy_update"
    v2_docs.mkdir(parents=True, exist_ok=True)
    for f in src_docs.iterdir():
        if f.is_file():
            shutil.copy2(f, v2_docs / f.name)

    _write_pdf(
        v2_docs / "shore_leave_and_attendance_policy.pdf",
        "Meridian Maritime Group - Shore Staff Leave & Attendance Policy (2026 Q4 Revision)",
        "Document ID: HR-POL-01-REV2 | Effective Date: 1 October 2026 | Applies to: Full-time Shore Staff",
        [
            (
                "1. Working Hours & Core Attendance",
                [
                    "Standard shore-office working hours are 09:00 to 17:30 local time, Monday through Friday (37.5 net working hours per week excluding a 60-minute lunch break).",
                    "Core collaboration hours are 10:00 to 15:00 local time. All shore staff must remain reachable on Microsoft Teams and corporate email during core hours.",
                ],
            ),
            (
                "2. Revised Annual Paid Leave & Carryover Rules",
                [
                    "Under the 2026 Q4 revision, full-time shore staff accrue 18 working days of paid annual leave per calendar year (1.5 days per completed month of service).",
                    "Carryover limit has been reduced: up to 3 unused annual leave days may be carried over into the next calendar year if used before February 28.",
                    "Notice period: requests exceeding 3 consecutive days require at least 14 calendar days advance approval.",
                    "Probationary Restriction: employees within their initial 90-day probation period may not borrow or take unaccrued paid annual leave unless an exception is co-signed by the HR Director.",
                ],
            ),
            (
                "3. Revised Sick Leave, Parental Leave & Bereavement",
                [
                    "Shore staff receive 10 working days of paid sick leave per year. Absences exceeding 2 consecutive working days require a licensed physician's medical certificate uploaded to Workday within 48 hours of return.",
                    "Parental Leave: primary caregivers receive 12 weeks of 100% paid parental leave; secondary caregivers receive 4 weeks of paid leave.",
                    "Bereavement Leave: up to 5 paid working days for the loss of an immediate family member.",
                    "Personal Travel Extensions on Business Trips: when combining personal weekend or leisure extensions with approved business travel, annual leave must be logged for every non-business weekday, and zero travel per-diem is payable on personal leave days (see Travel & Expense Policy HR-POL-02).",
                ],
            ),
        ],
    )
    return v2_docs


if __name__ == "__main__":
    d1 = build_demo_1_hr_policy()
    d2 = build_demo_2_ship_spares()
    d3 = build_demo_3_ungroundable_fixture()
    d1_reg = build_demo_1_regression_update()
    print(f"Generated Demo 1: {d1}")
    print(f"Generated Demo 1 Regression Docs: {d1_reg}")
    print(f"Generated Demo 2: {d2}")
    print(f"Generated Demo 3 (Groundability Block Fixture): {d3}")
