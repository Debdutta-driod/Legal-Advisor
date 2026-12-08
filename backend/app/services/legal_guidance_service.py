"""Verified Statutory & Legal Filing Pathways Service (zero invented citations)."""

from dataclasses import dataclass
import re
import time

from app.core.config import ResidencyRegion


@dataclass(frozen=True)
class VerifiedStatuteProvision:
    provision_id: str
    residency: ResidencyRegion
    problem_category: str
    keywords: tuple[str, ...]
    act_name: str
    sections: str
    filing_forum: str
    limitation_period: str
    why_it_applies: str
    pre_filing_steps: tuple[str, ...]
    official_source_url: str


# Curated, verified statutory provisions with official government/statutory references.
# Zero dynamic LLM fabrication of statute names or section numbers.
VERIFIED_STATUTES: tuple[VerifiedStatuteProvision, ...] = (
    # --- INDIA (IN) ---
    VerifiedStatuteProvision(
        provision_id="IN-CONTRACT-73-74",
        residency=ResidencyRegion.IN,
        problem_category="Contract / SLA Breach",
        keywords=("contract", "sla", "breach", "vendor", "software", "damages", "refund", "milestone", "delay", "service", "agreement"),
        act_name="Indian Contract Act, 1872",
        sections="Sections 73 & 74 (Compensation for loss/damage caused by breach of contract & liquidated damages)",
        filing_forum="Commercial Court / High Court (Original Commercial Division) based on pecuniary jurisdiction",
        limitation_period="3 years from date of breach (Limitation Act, 1963, Art. 55)",
        why_it_applies="Governs recovery of direct losses, milestone refunds, and reasonable liquidated damages when a service provider or counterparty fails to perform contractual obligations.",
        pre_filing_steps=(
            "Issue a formal written notice of breach with cure period per the agreement.",
            "Preserve SLA logs, milestone sign-offs, invoices, and written correspondence.",
            "Initiate mandatory Pre-Institution Mediation under Section 12A of the Commercial Courts Act, 2015 (if non-urgent commercial suit >= ₹3 lakh).",
        ),
        official_source_url="https://www.indiacode.nic.in/handle/123456789/2187",
    ),
    VerifiedStatuteProvision(
        provision_id="IN-COMM-12A",
        residency=ResidencyRegion.IN,
        problem_category="Commercial Dispute / Mediation",
        keywords=("commercial", "vendor", "invoice", "b2b", "business", "arbitration", "mediation", "payment", "dues"),
        act_name="Commercial Courts Act, 2015",
        sections="Section 2(1)(c) & Section 12A (Commercial Disputes & Mandatory Pre-Institution Mediation)",
        filing_forum="District / High Court Commercial Division & District Legal Services Authority (DLSA) for Mediation",
        limitation_period="Time spent in Section 12A mediation is excluded from limitation calculation",
        why_it_applies="Requires pre-institution mediation for commercial disputes of specified value (₹3 lakh+) before filing a civil commercial suit unless urgent interim relief is sought.",
        pre_filing_steps=(
            "Verify dispute value exceeds ₹3,00,000 specified value.",
            "File Form-1 mediation application with the jurisdictional DLSA.",
            "Obtain Non-Starter Report if counterparty refuses mediation before filing plaint.",
        ),
        official_source_url="https://www.indiacode.nic.in/handle/123456789/2156",
    ),
    VerifiedStatuteProvision(
        provision_id="IN-CONSUMER-35",
        residency=ResidencyRegion.IN,
        problem_category="Consumer Defect / Deficiency in Service",
        keywords=("consumer", "defect", "deficiency", "product", "ecommerce", "fraud", "refund", "warranty", "overcharge", "customer"),
        act_name="Consumer Protection Act, 2019",
        sections="Sections 2(7), 2(11), 35 & 38 (Consumer Rights, Deficiency in Service & District Commission Complaint)",
        filing_forum="District / State / National Consumer Disputes Redressal Commission (DCDRC / SCDRC / NCDRC)",
        limitation_period="2 years from the date the cause of action arises (Section 69)",
        why_it_applies="Allows individual consumers or end-buyers to seek replacement, refund, compensation, and discontinuation of unfair trade practices.",
        pre_filing_steps=(
            "Send a written demand/grievance notice to the seller/service provider.",
            "Collect tax invoices, warranty card, screenshots, and payment proof.",
            "File online via the e-Daakhil / e-Jagriti portal in the District Commission where the complainant resides or works.",
        ),
        official_source_url="https://www.indiacode.nic.in/handle/123456789/15256",
    ),
    VerifiedStatuteProvision(
        provision_id="IN-NI-138",
        residency=ResidencyRegion.IN,
        problem_category="Payment Default / Cheque Dishonour",
        keywords=("cheque", "bounce", "dishonour", "payment", "default", "unpaid", "debt", "money"),
        act_name="Negotiable Instruments Act, 1881",
        sections="Sections 138 & 142 (Dishonour of Cheque for Insufficiency of Funds)",
        filing_forum="Judicial Magistrate First Class (JMFC) / Metropolitan Magistrate Court",
        limitation_period="Strict statutory timeline: 30 days for demand notice; 15 days cure; 30 days to file complaint",
        why_it_applies="Provides criminal and compensatory remedy when a cheque issued toward a legally enforceable debt is returned unpaid.",
        pre_filing_steps=(
            "Obtain bank return memo within cheque validity (3 months).",
            "Send statutory legal demand notice within 30 days of receiving bank memo.",
            "Wait 15 days from receipt of notice; file complaint within next 30 days if unpaid.",
        ),
        official_source_url="https://www.indiacode.nic.in/handle/123456789/2189",
    ),
    VerifiedStatuteProvision(
        provision_id="IN-DPDP-2023",
        residency=ResidencyRegion.IN,
        problem_category="Data Privacy / Unauthorized Data Use",
        keywords=("privacy", "data", "leak", "breach", "consent", "personal", "dpdp", "unauthorized", "erasure"),
        act_name="Digital Personal Data Protection Act, 2023 (DPDP Act)",
        sections="Sections 6, 8, 12 & 13 (Consent, Data Fiduciary Obligations, Right to Erasure & Grievance Redressal)",
        filing_forum="Data Fiduciary Grievance Officer -> Data Protection Board of India (DPBI)",
        limitation_period="Promptly after exhausting internal grievance redressal with Data Fiduciary",
        why_it_applies="Protects individuals whose digital personal data is processed without valid consent or leaked due to lack of reasonable security safeguards.",
        pre_filing_steps=(
            "Submit written grievance/erasure request to the organization's Grievance Officer / DPO.",
            "Retain acknowledgement receipt and proof of non-response or breach impact.",
            "Escalate complaint to the Data Protection Board of India if unresolved.",
        ),
        official_source_url="https://www.indiacode.nic.in/handle/123456789/22037",
    ),
    VerifiedStatuteProvision(
        provision_id="IN-LABOR-WAGES",
        residency=ResidencyRegion.IN,
        problem_category="Employment / Unpaid Wages & Termination",
        keywords=("employment", "salary", "wages", "termination", "fired", "notice", "workplace", "harassment", "severance", "job"),
        act_name="Industrial Disputes Act, 1947 & Payment of Wages Act, 1936",
        sections="Sections 2A, 25F (Retrenchment Conditions) & Section 15 (Claims for Deductions/Delayed Wages)",
        filing_forum="Labour Court / Industrial Tribunal / Authority under Payment of Wages Act (or Civil Court for managerial roles)",
        limitation_period="1 year under Payment of Wages Act; 3 years for Section 2A direct industrial dispute",
        why_it_applies="Protects employees facing unlawful termination without statutory notice/compensation or withheld salary and statutory dues.",
        pre_filing_steps=(
            "Check employment contract classification (workman vs. managerial) and notice clause.",
            "Send formal demand for relieving letter, full-and-final settlement, and unpaid wages.",
            "File conciliation application before the Regional Labour Commissioner.",
        ),
        official_source_url="https://www.indiacode.nic.in/handle/123456789/1394",
    ),
    # --- EUROPEAN UNION (EU) ---
    VerifiedStatuteProvision(
        provision_id="EU-GDPR-77-82",
        residency=ResidencyRegion.EU,
        problem_category="Data Breach / Privacy Violation",
        keywords=("gdpr", "privacy", "data", "breach", "consent", "erasure", "leak", "personal", "tracking"),
        act_name="General Data Protection Regulation (EU) 2016/679 (GDPR)",
        sections="Articles 17, 77, 79 & 82 (Right to Erasure, Supervisory Complaint, Judicial Remedy & Compensation)",
        filing_forum="National Data Protection Supervisory Authority (e.g., BfDI / CNIL) or Member State Civil Court",
        limitation_period="Subject to national Member State limitation rules (typically 3–5 years)",
        why_it_applies="Grants data subjects the right to lodge complaints, demand erasure, and claim material/non-material damages for unlawful data processing or breaches.",
        pre_filing_steps=(
            "Submit Article 15/17 formal request to the controller's Data Protection Officer (DPO).",
            "Document response deadlines (1 month under Article 12(3)).",
            "File complaint with supervisory authority (Art. 77) or civil claim for compensation (Art. 82).",
        ),
        official_source_url="https://eur-lex.europa.eu/eli/reg/2016/679/oj",
    ),
    VerifiedStatuteProvision(
        provision_id="EU-CONSUMER-2011-83",
        residency=ResidencyRegion.EU,
        problem_category="Consumer / Contract & Cross-Border Dispute",
        keywords=("consumer", "contract", "refund", "ecommerce", "service", "breach", "invoice", "withdrawal", "sla"),
        act_name="Consumer Rights Directive 2011/83/EU & Brussels I bis Regulation (EU) No 1215/2012",
        sections="Articles 9–14 (Right of Withdrawal & Refunds) & Art. 7/17–19 (Jurisdiction in Contract/Consumer Matters)",
        filing_forum="Consumer's Member State Court or European Small Claims Procedure (Regulation (EC) 861/2007, <= €5,000)",
        limitation_period="Determined by applicable national contract law (typically 2–3 years)",
        why_it_applies="Establishes clear refund/withdrawal obligations and lets EU consumers sue cross-border traders in their local Member State courts.",
        pre_filing_steps=(
            "Send written notice of non-performance or withdrawal.",
            "Preserve order confirmations, terms of service, and payment receipts.",
            "Consider European Small Claims Form A for cross-border claims up to €5,000.",
        ),
        official_source_url="https://eur-lex.europa.eu/eli/dir/2011/83/oj",
    ),
    # --- UNITED STATES (US) ---
    VerifiedStatuteProvision(
        provision_id="US-CONTRACT-UCC",
        residency=ResidencyRegion.US,
        problem_category="Commercial / Software & Contract Breach",
        keywords=("contract", "sla", "breach", "vendor", "software", "refund", "damages", "warranty", "goods", "invoice"),
        act_name="Uniform Commercial Code (UCC Article 2) & State Common Law Contract",
        sections="UCC §§ 2-601, 2-711, 2-714 & 28 U.S.C. § 1332 (Remedies for Breach & Federal Diversity Jurisdiction)",
        filing_forum="State Trial / Commercial Court (or U.S. District Court if diversity + >$75,000)",
        limitation_period="4 years for UCC sale of goods (§ 2-725); 3–6 years for state written contract claims",
        why_it_applies="Provides remedies including cover, expectation damages, and restitution when a vendor breaches delivery or warranty obligations.",
        pre_filing_steps=(
            "Check governing-law, forum-selection, and mandatory arbitration clauses in the contract.",
            "Send formal Notice of Breach & Cure Demand preserving all electronic records (litigation hold).",
            "Quantify direct vs. consequential damages under limitation-of-liability terms.",
        ),
        official_source_url="https://www.law.cornell.edu/ucc/2",
    ),
    VerifiedStatuteProvision(
        provision_id="US-FLSA-29USC",
        residency=ResidencyRegion.US,
        problem_category="Employment / Unpaid Wages & Overtime",
        keywords=("employment", "wages", "salary", "overtime", "termination", "fired", "labor", "pay"),
        act_name="Fair Labor Standards Act (FLSA), 29 U.S.C. § 201 et seq.",
        sections="29 U.S.C. §§ 206, 207 & 216(b) (Minimum Wage, Overtime & Liquidated Damages Private Action)",
        filing_forum="U.S. District Court / State Court or U.S. Department of Labor (Wage & Hour Division)",
        limitation_period="2 years (3 years for willful violations under 29 U.S.C. § 255)",
        why_it_applies="Permits recovery of unpaid minimum wages/overtime plus equal liquidated damages and attorney fees.",
        pre_filing_steps=(
            "Gather pay stubs, timecards, offer letter, and classification details.",
            "Check state wage-payment statutes for additional statutory penalties.",
            "Evaluate agency filing vs. federal/state court complaint.",
        ),
        official_source_url="https://uscode.house.gov/view.xhtml?path=/prelim@title29/chapter8&edition=prelim",
    ),
)


class LegalPathwaysService:
    """Matches customer problems to curated, verifiable statutes and filing procedures."""

    def advise_filing_pathways(
        self,
        problem_description: str,
        residency: ResidencyRegion,
        case_type_hint: str | None = None,
    ) -> list[tuple[VerifiedStatuteProvision, float]]:
        haystack = f"{problem_description} {case_type_hint or ''}".lower()
        tokens = set(re.findall(r"[a-z0-9]{2,}", haystack))

        regional_statutes = [s for s in VERIFIED_STATUTES if s.residency == residency]
        scored: list[tuple[VerifiedStatuteProvision, float]] = []

        for stat in regional_statutes:
            hits = sum(1 for kw in stat.keywords if kw in haystack or kw in tokens)
            if hits > 0:
                score = round(min(0.98, 0.45 + hits * 0.12), 2)
                scored.append((stat, score))

        # If broad query has no keyword match, return regional baseline pathways with lower relevance
        if not scored:
            return [(s, 0.35) for s in regional_statutes[:2]]

        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:4]
