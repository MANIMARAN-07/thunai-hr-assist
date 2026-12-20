from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from hr_rag.document_loader import load_policy_markdown


@dataclass(frozen=True)
class PolicyDocument:
    id: str
    title: str
    summary: str
    content_md: str
    toc: list[str] = field(default_factory=list)


def _clean_policy_body(raw_md: str) -> str:
    return re.sub(r"<!--\s*PAGE:\s*(\d+)\s*-->", r"\n*— Page \1 —*\n", raw_md, flags=re.IGNORECASE).strip()


def load_policy_catalog(policy_path: Path) -> list[PolicyDocument]:
    catalog: list[PolicyDocument] = []

    if policy_path.exists():
        raw_md = policy_path.read_text(encoding="utf-8")
        cleaned_md = _clean_policy_body(raw_md)
        docs = load_policy_markdown(policy_path)
        sections: list[str] = []
        for d in docs:
            sec = str(d.metadata.get("section", "")).strip()
            if sec and sec not in sections and not sec.startswith("Wednesday Solutions"):
                sections.append(sec)

        intro = (
            "Covers paid time off, sick and casual leave, annual leave carry-forward and encashment, "
            "comp off, maternity leave, leave application steps, and the annual public holiday calendar. "
            "Compiled from the open-source Wednesday Solutions Employee Handbook."
        )
        catalog.append(
            PolicyDocument(
                id="leave-pto-policy",
                title="Employee Leave & Paid Time Off Policy",
                summary=intro,
                content_md=f"{intro}\n\n---\n\n{cleaned_md}",
                toc=sections,
            )
        )

    catalog.extend(
        [
            PolicyDocument(
                id="attendance-working-hours",
                title="Attendance & Working Hours Policy",
                summary="Describes standard working hours, daily check-ins, flexible schedules, breaks, and absence reporting expectations.",
                content_md=(
                    "Describes standard working hours, daily check-ins, flexible schedules, breaks, and absence reporting expectations.\n\n"
                    "*Note: General reference document for Policy Library browsing. Live verified Q&A uses the Employee Leave & Paid Time Off Policy.*\n\n"
                    "---\n\n"
                    "## Standard Working Hours\n\n"
                    "- Full-time employees typically work a standard five-day week (Monday to Friday), 8 productive hours per day.\n"
                    "- Core collaboration hours help teams stay available for standups, reviews, and handoffs.\n\n"
                    "## Flexible Timing & Breaks\n\n"
                    "- Start and end times can be adjusted slightly with reporting manager approval as long as team commitments are met.\n"
                    "- Employees are encouraged to take short breaks and a regular lunch break during the workday.\n\n"
                    "## Recording Attendance & Time Off\n\n"
                    "- Planned absences must be entered in the HRMS and shared with the reporting manager in advance.\n"
                    "- Unplanned absences due to illness or emergencies should be communicated as early as possible on the same day.\n\n"
                    "## Late Arrivals & Unapproved Absence\n\n"
                    "- Frequent late arrivals or missed core hours should be discussed with the reporting manager.\n"
                    "- Absence without prior notice or approval may be treated as unapproved leave."
                ),
                toc=[
                    "Standard Working Hours",
                    "Flexible Timing & Breaks",
                    "Recording Attendance & Time Off",
                    "Late Arrivals & Unapproved Absence",
                ],
            ),
            PolicyDocument(
                id="workplace-remote-policy",
                title="Workplace & Remote Work Policy",
                summary="Outlines expectations for remote and hybrid work, communication norms, deliverable ownership, and workplace conduct.",
                content_md=(
                    "Outlines expectations for remote and hybrid work, communication norms, deliverable ownership, and workplace conduct.\n\n"
                    "*Note: General reference document for Policy Library browsing. Live verified Q&A uses the Employee Leave & Paid Time Off Policy.*\n\n"
                    "---\n\n"
                    "## Remote & Hybrid Eligibility\n\n"
                    "- Employees may work remotely based on role requirements and manager approval.\n"
                    "- Planned remote days should be coordinated with the team to maintain smooth collaboration.\n\n"
                    "## Deliverables & Accountability\n\n"
                    "- When working from home, employees are expected to stay reachable during agreed working hours and meet committed deliverables.\n"
                    "- Consistent communication on task progress and blockers keeps distributed teams aligned.\n\n"
                    "## Workspace & Data Security\n\n"
                    "- Use company-approved devices, secure networks, and lock screens whenever stepping away.\n"
                    "- Confidential company and client data must never be shared on unauthorized personal tools.\n\n"
                    "## Respectful Workplace Conduct\n\n"
                    "- Employees are expected to treat colleagues, clients, and partners with respect across both physical and online workspaces."
                ),
                toc=[
                    "Remote & Hybrid Eligibility",
                    "Deliverables & Accountability",
                    "Workspace & Data Security",
                    "Respectful Workplace Conduct",
                ],
            ),
            PolicyDocument(
                id="travel-expense-policy",
                title="Travel & Expense Reimbursement Policy",
                summary="Explains pre-approval for business travel, eligible expense categories, receipt requirements, and reimbursement timelines.",
                content_md=(
                    "Explains pre-approval for business travel, eligible expense categories, receipt requirements, and reimbursement timelines.\n\n"
                    "*Note: General reference document for Policy Library browsing. Live verified Q&A uses the Employee Leave & Paid Time Off Policy.*\n\n"
                    "---\n\n"
                    "## Pre-Approval\n\n"
                    "- Business travel and out-of-pocket expenses should be approved by the reporting manager before booking or purchase.\n"
                    "- Economy class transport and reasonably priced accommodation are recommended unless otherwise authorized.\n\n"
                    "## Eligible Expenses\n\n"
                    "- Work-related travel (flights, trains, local cabs, mileage for approved trips).\n"
                    "- Hotel lodging during authorized client visits or offsites.\n"
                    "- Client meals and pre-approved work tools or software subscriptions.\n\n"
                    "## Submitting Receipts\n\n"
                    "- Submit itemized digital invoices or receipts with date, vendor, amount, and business purpose.\n"
                    "- Claims should normally be filed within 15 to 30 days of incurring the expense.\n\n"
                    "## Review & Payout\n\n"
                    "- Finance reviews approved claims against receipts and policy limits.\n"
                    "- Valid reimbursements are typically paid out alongside the next payroll cycle.\n\n"
                    "## Non-Reimbursable Items\n\n"
                    "- Personal entertainment, traffic fines, unapproved upgrades, and expenses without valid receipts are not eligible."
                ),
                toc=[
                    "Pre-Approval",
                    "Eligible Expenses",
                    "Submitting Receipts",
                    "Review & Payout",
                    "Non-Reimbursable Items",
                ],
            ),
        ]
    )
    return catalog


def find_policy(catalog: list[PolicyDocument], policy_id: str) -> PolicyDocument | None:
    for doc in catalog:
        if doc.id == policy_id:
            return doc
    return catalog[0] if catalog else None
