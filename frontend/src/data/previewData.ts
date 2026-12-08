import {
  ClientHistoryResponse,
  ResidencyRegion,
  SimilarCaseStudiesResponse,
  StatutePathwayItem,
} from '../types/legal';

export interface PreviewClientBundle {
  label: string;
  complianceFramework: string;
  defaultProblem: string;
  history: ClientHistoryResponse;
  revealedFields: {
    full_name: string;
    contact: string;
    national_id: string;
  };
  sampleSimilarCases: SimilarCaseStudiesResponse;
}

export const PROBLEM_PRESETS: Record<ResidencyRegion, { label: string; prompt: string }[]> = {
  IN: [
    {
      label: 'Software / SLA Breach',
      prompt:
        'Vendor missed three contractual delivery milestones and refused refund under our Master Services Agreement.',
    },
    {
      label: 'Consumer Product / Service Defect',
      prompt:
        'Customer paid in full for an annual service plan, merchant failed to deliver and denied refund.',
    },
    {
      label: 'Cheque Dishonour / Payment Default',
      prompt:
        'Client received a post-dated cheque for unpaid commercial dues that bounced for insufficient funds.',
    },
    {
      label: 'Data Leak / Privacy Violation',
      prompt:
        'Customer personal data was processed without consent and leaked by a vendor without grievance redressal.',
    },
    {
      label: 'Unpaid Salary / Termination',
      prompt:
        'Employee was terminated without statutory notice pay and two months of earned salary remain withheld.',
    },
  ],
  EU: [
    {
      label: 'GDPR Data Breach / Erasure',
      prompt:
        'Organization failed to erase personal records within 30 days and exposed customer email addresses in a breach.',
    },
    {
      label: 'Cross-Border Consumer Refund',
      prompt:
        'EU buyer exercised withdrawal rights within 14 days for defective digital service but trader withheld refund.',
    },
  ],
  US: [
    {
      label: 'Vendor Contract / UCC Breach',
      prompt:
        'Software/equipment supplier delivered non-conforming deliverables and breached contractual SLA warranties.',
    },
    {
      label: 'Unpaid Wages / Overtime',
      prompt:
        'Employee worked over 40 hours weekly without statutory overtime pay or final paycheck.',
    },
  ],
};

interface StatuteEntry extends StatutePathwayItem {
  residency: ResidencyRegion;
  keywords: string[];
}

export const VERIFIED_STATUTE_REGISTRY: StatuteEntry[] = [
  {
    provision_id: 'IN-CONTRACT-73-74',
    residency: 'IN',
    problem_category: 'Contract / SLA Breach',
    keywords: ['contract', 'sla', 'breach', 'vendor', 'software', 'milestone', 'refund', 'damages', 'agreement', 'service'],
    act_name: 'Indian Contract Act, 1872',
    sections: 'Sections 73 & 74 (Damages for Breach & Liquidated Damages)',
    filing_forum: 'Commercial Court / High Court (Original Commercial Division)',
    limitation_period: '3 years from breach (Limitation Act, 1963, Art. 55)',
    why_it_applies:
      'Entitles the aggrieved party to recover direct losses, milestone refunds, and reasonable liquidated damages arising from contractual non-performance.',
    pre_filing_steps: [
      'Issue formal written Breach & Cure Notice per the Master Services Agreement.',
      'Preserve signed SOWs, milestone logs, invoices, and written escalation emails.',
      'Complete mandatory Pre-Institution Mediation under Section 12A (Commercial Courts Act) if claim >= ₹3 lakh.',
    ],
    relevance_score: 0.94,
    official_source_url: 'https://www.indiacode.nic.in/handle/123456789/2187',
  },
  {
    provision_id: 'IN-COMM-12A',
    residency: 'IN',
    problem_category: 'Commercial Dispute / Mediation',
    keywords: ['commercial', 'vendor', 'invoice', 'b2b', 'business', 'mediation', 'payment', 'dues', 'msa'],
    act_name: 'Commercial Courts Act, 2015',
    sections: 'Section 2(1)(c) & Section 12A (Mandatory Pre-Institution Mediation)',
    filing_forum: 'District Legal Services Authority (DLSA) -> Commercial Court',
    limitation_period: 'Mediation duration excluded from statutory limitation clock',
    why_it_applies:
      'Mandates pre-institution mediation for commercial disputes of ₹3 lakh or more unless urgent interim relief is required.',
    pre_filing_steps: [
      'Confirm dispute meets the ₹3,00,000 commercial specified-value threshold.',
      'Submit Form-1 mediation request to the jurisdictional DLSA.',
      'Obtain Non-Starter Report before filing the commercial plaint if counterparty defaults.',
    ],
    relevance_score: 0.88,
    official_source_url: 'https://www.indiacode.nic.in/handle/123456789/2156',
  },
  {
    provision_id: 'IN-CONSUMER-35',
    residency: 'IN',
    problem_category: 'Consumer Defect / Deficiency in Service',
    keywords: ['consumer', 'defect', 'deficiency', 'product', 'ecommerce', 'fraud', 'refund', 'warranty', 'customer', 'plan'],
    act_name: 'Consumer Protection Act, 2019',
    sections: 'Sections 2(7), 2(11), 35 & 38 (Deficiency in Service & District Commission)',
    filing_forum: 'District / State / National Consumer Disputes Redressal Commission',
    limitation_period: '2 years from cause of action (Section 69)',
    why_it_applies:
      'Enables consumers to demand full refund, replacement, and compensation for unfair trade practices or service deficiencies.',
    pre_filing_steps: [
      'Send written grievance / refund notice to the seller or grievance officer.',
      'Compile tax invoice, terms of sale, payment receipt, and chat/email logs.',
      'File online via e-Jagriti / e-Daakhil in the complainant’s home District Commission.',
    ],
    relevance_score: 0.92,
    official_source_url: 'https://www.indiacode.nic.in/handle/123456789/15256',
  },
  {
    provision_id: 'IN-NI-138',
    residency: 'IN',
    problem_category: 'Cheque Dishonour / Payment Default',
    keywords: ['cheque', 'bounce', 'dishonour', 'payment', 'default', 'unpaid', 'debt', 'money', 'funds'],
    act_name: 'Negotiable Instruments Act, 1881',
    sections: 'Sections 138 & 142 (Cheque Dishonour Criminal & Compensatory Remedy)',
    filing_forum: 'Judicial Magistrate First Class (JMFC) / Metropolitan Magistrate Court',
    limitation_period: 'Strict: 30d notice -> 15d cure window -> 30d to file complaint',
    why_it_applies:
      'Imposes statutory liability and fine/compensation up to twice the cheque amount when a cheque bounces for insufficient funds.',
    pre_filing_steps: [
      'Collect bank return memo within cheque validity.',
      'Dispatch statutory legal demand notice within 30 days of bank memo.',
      'File Section 138 complaint within 30 days after the 15-day cure window expires.',
    ],
    relevance_score: 0.95,
    official_source_url: 'https://www.indiacode.nic.in/handle/123456789/2189',
  },
  {
    provision_id: 'IN-DPDP-2023',
    residency: 'IN',
    problem_category: 'Data Privacy / Unauthorized Data Use',
    keywords: ['privacy', 'data', 'leak', 'breach', 'consent', 'personal', 'dpdp', 'erasure', 'unauthorized'],
    act_name: 'Digital Personal Data Protection Act, 2023 (DPDP Act)',
    sections: 'Sections 6, 8, 12 & 13 (Consent, Safeguards, Erasure & Grievance Board)',
    filing_forum: 'Data Fiduciary Grievance Officer -> Data Protection Board of India',
    limitation_period: 'Escalate promptly after exhausting Data Fiduciary grievance channel',
    why_it_applies:
      'Protects Data Principals against unauthorized data processing, failure to honor erasure requests, or security breaches.',
    pre_filing_steps: [
      'Lodge formal grievance with the organization’s Data Protection / Grievance Officer.',
      'Preserve timestamped request receipt and breach notifications.',
      'Escalate unresolved complaint to the Data Protection Board of India.',
    ],
    relevance_score: 0.93,
    official_source_url: 'https://www.indiacode.nic.in/handle/123456789/22037',
  },
  {
    provision_id: 'IN-LABOR-WAGES',
    residency: 'IN',
    problem_category: 'Employment / Unpaid Wages & Termination',
    keywords: ['employment', 'salary', 'wages', 'termination', 'fired', 'notice', 'severance', 'employee', 'withheld'],
    act_name: 'Industrial Disputes Act, 1947 & Payment of Wages Act, 1936',
    sections: 'Sections 2A, 25F (Retrenchment) & Section 15 (Delayed/Deducted Wages)',
    filing_forum: 'Labour Commissioner / Labour Court / Civil Court (for managerial staff)',
    limitation_period: '1 year (Payment of Wages); 3 years (Section 2A Industrial Dispute)',
    why_it_applies:
      'Governs recovery of withheld salary, notice pay, and challenges to unlawful termination without statutory retrenchment compliance.',
    pre_filing_steps: [
      'Review appointment letter, notice period, and statutory role classification.',
      'Issue written demand for full-and-final settlement and relieving documentation.',
      'Submit conciliation claim to the Regional Labour Commissioner.',
    ],
    relevance_score: 0.91,
    official_source_url: 'https://www.indiacode.nic.in/handle/123456789/1394',
  },
  {
    provision_id: 'EU-GDPR-77-82',
    residency: 'EU',
    problem_category: 'Data Breach / Privacy Violation',
    keywords: ['gdpr', 'privacy', 'data', 'breach', 'consent', 'erasure', 'leak', 'personal', 'email', '30'],
    act_name: 'General Data Protection Regulation (EU) 2016/679 (GDPR)',
    sections: 'Articles 17, 77, 79 & 82 (Right to Erasure, Complaint & Compensation)',
    filing_forum: 'National Supervisory Authority (e.g., BfDI / CNIL) or Member State Civil Court',
    limitation_period: 'Member State limitation period (typically 3–5 years)',
    why_it_applies:
      'Grants EU individuals enforceable erasure rights, regulatory complaint standing, and financial compensation for material or non-material harm.',
    pre_filing_steps: [
      'Send formal Article 17 erasure/access request to the controller’s DPO.',
      'Track the mandatory 1-month response window under Article 12(3).',
      'File Art. 77 regulatory complaint or Art. 82 civil damages claim.',
    ],
    relevance_score: 0.96,
    official_source_url: 'https://eur-lex.europa.eu/eli/reg/2016/679/oj',
  },
  {
    provision_id: 'EU-CONSUMER-2011-83',
    residency: 'EU',
    problem_category: 'Consumer / Contract & Cross-Border Refund',
    keywords: ['consumer', 'contract', 'refund', 'withdrawal', '14', 'digital', 'service', 'trader', 'defective'],
    act_name: 'Consumer Rights Directive 2011/83/EU & Brussels I bis (EU) 1215/2012',
    sections: 'Articles 9–14 (Withdrawal & Refunds) & Art. 17–19 (Consumer Jurisdiction)',
    filing_forum: 'Consumer’s Local Member State Court or European Small Claims (<= €5,000)',
    limitation_period: 'National contract limitation (typically 2–3 years)',
    why_it_applies:
      'Protects statutory 14-day withdrawal and refund rights and lets EU buyers sue cross-border traders in their home courts.',
    pre_filing_steps: [
      'Send unambiguous written withdrawal/defect notice to trader.',
      'Collect order invoice, payment proof, and service terms.',
      'Use European Small Claims Form A for cross-border claims up to €5,000.',
    ],
    relevance_score: 0.91,
    official_source_url: 'https://eur-lex.europa.eu/eli/dir/2011/83/oj',
  },
  {
    provision_id: 'US-CONTRACT-UCC',
    residency: 'US',
    problem_category: 'Commercial / Software & Contract Breach',
    keywords: ['contract', 'sla', 'breach', 'vendor', 'software', 'ucc', 'warranty', 'supplier', 'deliverables'],
    act_name: 'Uniform Commercial Code (UCC Art. 2) & State Contract Law',
    sections: 'UCC §§ 2-601, 2-711, 2-714 & 28 U.S.C. § 1332 (Diversity Jurisdiction)',
    filing_forum: 'State Trial / Commercial Court (or U.S. District Court if >$75k diversity)',
    limitation_period: '4 years (UCC § 2-725); 3–6 years for state written contracts',
    why_it_applies:
      'Provides buyer rejection, cover, restitution, and breach-of-warranty remedies when suppliers fail contractual deliverables.',
    pre_filing_steps: [
      'Verify governing-law, venue, and arbitration clauses in the executed contract.',
      'Send written Notice of Breach & Cure Demand with litigation-hold preservation.',
      'Calculate direct vs. consequential damages under liability caps.',
    ],
    relevance_score: 0.93,
    official_source_url: 'https://www.law.cornell.edu/ucc/2',
  },
  {
    provision_id: 'US-FLSA-29USC',
    residency: 'US',
    problem_category: 'Employment / Unpaid Wages & Overtime',
    keywords: ['employment', 'wages', 'salary', 'overtime', 'pay', 'paycheck', '40', 'employee'],
    act_name: 'Fair Labor Standards Act (FLSA), 29 U.S.C. § 201 et seq.',
    sections: '29 U.S.C. §§ 206, 207 & 216(b) (Overtime, Minimum Wage & Liquidated Damages)',
    filing_forum: 'U.S. District Court / State Court or U.S. Dept. of Labor (WHD)',
    limitation_period: '2 years (3 years for willful violations, 29 U.S.C. § 255)',
    why_it_applies:
      'Allows employees to recover unpaid wages/overtime plus equal liquidated damages and mandatory attorney fee-shifting.',
    pre_filing_steps: [
      'Compile pay stubs, time logs, offer letter, and exempt/non-exempt job duties.',
      'Check parallel state wage-theft statutes for higher statutory penalties.',
      'Evaluate DOL Wage & Hour complaint vs. federal/state civil action.',
    ],
    relevance_score: 0.92,
    official_source_url: 'https://uscode.house.gov/view.xhtml?path=/prelim@title29/chapter8&edition=prelim',
  },
];

export function matchLocalStatutes(
  problem: string,
  residency: ResidencyRegion
): StatutePathwayItem[] {
  const hay = problem.toLowerCase();
  const regional = VERIFIED_STATUTE_REGISTRY.filter((s) => s.residency === residency);
  const scored = regional
    .map((stat) => {
      const hits = stat.keywords.filter((kw) => hay.includes(kw)).length;
      const score = hits > 0 ? Math.min(0.98, 0.52 + hits * 0.1) : 0.35;
      return { stat, hits, score };
    })
    .filter((entry) => entry.hits > 0);

  const chosen = scored.length > 0 ? scored : regional.slice(0, 2).map((stat) => ({ stat, hits: 0, score: 0.4 }));
  chosen.sort((a, b) => b.score - a.score);
  return chosen.slice(0, 4).map(({ stat, score }) => ({
    provision_id: stat.provision_id,
    problem_category: stat.problem_category,
    act_name: stat.act_name,
    sections: stat.sections,
    filing_forum: stat.filing_forum,
    limitation_period: stat.limitation_period,
    why_it_applies: stat.why_it_applies,
    pre_filing_steps: stat.pre_filing_steps,
    relevance_score: Number(score.toFixed(2)),
    official_source_url: stat.official_source_url,
  }));
}

export const PREVIEW_CLIENTS: PreviewClientBundle[] = [
  {
    label: 'India Filing Cell (DPDP Act 2023)',
    complianceFramework: 'DPDP Act 2023 & Indian Bar Confidentiality (asia-south1)',
    defaultProblem:
      'Software vendor missed three contractual SLA milestones and refused to refund milestone advance despite written cure notice.',
    revealedFields: {
      full_name: 'Aarav Mehta',
      contact: 'aarav.mehta@example.in | +91-9810012345',
      national_id: 'ABCDE1234F',
    },
    history: {
      client: {
        client_id: '00000000-0000-0000-0000-000000000101',
        client_code: 'CL-IN-00101',
        residency: 'IN',
        filing_court: 'High Court of Delhi',
        full_name_masked: '********hta',
        contact_masked: '*********2345',
        national_id_masked: '******234F',
        retention_until: '2036-12-01T00:00:00Z',
        legal_hold: false,
        consent_active: true,
      },
      cases: [
        {
          case_id: '00000000-0000-0000-0000-000000000201',
          case_number_mask: 'CS-2023-***42',
          case_title: 'Software Vendor SLA Breach & Liquidated Damages Claim',
          case_type: 'Contract Dispute',
          court_name: 'High Court of Delhi',
          jurisdiction: 'Delhi, India',
          filed_date: '2023-04-12',
          closed_date: '2024-01-18',
          status: 'settled',
          outcome_category: 'Settled',
          case_notes:
            'Claimant sought liquidated damages under Section 74 following repeated milestone delivery failures.',
          outcome_detail: 'Mediated settlement resulting in 60% milestone fee refund.',
        },
        {
          case_id: '00000000-0000-0000-0000-000000000202',
          case_number_mask: 'CC-2024-***19',
          case_title: 'Enterprise SaaS Renewal Overcharge & Deficiency Notice',
          case_type: 'Consumer / Commercial',
          court_name: 'DCDRC New Delhi',
          jurisdiction: 'Delhi, India',
          filed_date: '2024-06-05',
          closed_date: null,
          status: 'open',
          outcome_category: 'Pending Hearing',
          case_notes:
            'Disputed unauthorized auto-renewal deduction and failure to provide uptime credits.',
          outcome_detail: 'Notice issued to opposite party; mediation scheduled.',
        },
      ],
      consultations: [
        {
          consultation_id: '00000000-0000-0000-0000-000000000301',
          case_id: '00000000-0000-0000-0000-000000000201',
          consulted_at: '2023-05-02T10:00:00Z',
          duration_minutes: 45,
          notes: 'Reviewed MSA termination clause and cure notice timeline.',
          advice_given: 'Issue formal 30-day cure notice and Section 12A mediation before suit.',
        },
      ],
      documents: [
        {
          document_id: '00000000-0000-0000-0000-000000000401',
          case_id: '00000000-0000-0000-0000-000000000201',
          doc_type: 'Settlement',
          title: 'Mediated Settlement Deed',
          mime_type: 'application/pdf',
          size_bytes: 245120,
          uploaded_at: '2024-01-20T12:00:00Z',
          view_only_url:
            '/api/v1/clients/00000000-0000-0000-0000-000000000101/documents/00000000-0000-0000-0000-000000000401/view',
        },
      ],
      watermark_text: 'CONFIDENTIAL READ-ONLY | advisor@lexvault.example | SID:8f31a92c | 2026-12-08',
      read_only: true,
      response_ms: 142.4,
    },
    sampleSimilarCases: {
      source_case_id: '00000000-0000-0000-0000-000000000201',
      anonymized_query_used:
        'Contract Dispute Delhi, India Software Vendor SLA Breach & Liquidated Damages Claim',
      disclaimer: 'AI output supports, but does not replace, professional legal judgment.',
      response_ms: 294.2,
      results: [
        {
          case_study_id: 'cs-in-001',
          anonymized_title: 'Enterprise Buyer v. Software Vendor Corp.',
          summary:
            'Software vendor breached SLA delivery milestones; court evaluated reasonable pre-estimate of liquidated damages under Section 74 of the Indian Contract Act.',
          jurisdiction: 'Delhi, India',
          court: 'High Court of Delhi',
          year: 2023,
          outcome: 'Partial milestone refund awarded following Section 12A mediation.',
          relevance_reason: 'Matched legal domain (Contract Dispute); same jurisdiction (Delhi, India)',
          similarity_score: 0.93,
          source_type: 'public_judgment',
          neutral_citation: '2023 DHC 1001',
          source_url: 'https://www.indiacode.nic.in/handle/123456789/2187',
        },
        {
          case_study_id: 'cs-in-002',
          anonymized_title: 'Tech Services Firm v. Cloud Integrator Ltd.',
          summary:
            'Claimant proved formal 30-day cure notice prior to termination and recovered unutilized advance fees under Section 73.',
          jurisdiction: 'Delhi, India',
          court: 'High Court of Delhi',
          year: 2024,
          outcome: 'Refund of advance milestone fees with interest.',
          relevance_reason: 'Shared cure-notice and advance refund facts',
          similarity_score: 0.87,
          source_type: 'anonymized_internal',
          neutral_citation: '2024 INT-DHC 044',
          source_url: 'https://www.indiacode.nic.in/handle/123456789/2156',
        },
      ],
    },
  },
  {
    label: 'EU Filing Cell (GDPR)',
    complianceFramework: 'GDPR & Strict EU Data Residency (europe-west3)',
    defaultProblem:
      'Cloud processor exposed personal customer email records in a breach and failed to fulfill GDPR erasure request within 30 days.',
    revealedFields: {
      full_name: 'Lukas Weber',
      contact: 'lukas.weber@example.de | +49-1511234567',
      national_id: 'DE-99887766',
    },
    history: {
      client: {
        client_id: '00000000-0000-0000-0000-000000000102',
        client_code: 'CL-EU-00202',
        residency: 'EU',
        filing_court: 'Landgericht Frankfurt am Main',
        full_name_masked: '******ber',
        contact_masked: '*******4567',
        national_id_masked: '******7766',
        retention_until: '2035-06-30T00:00:00Z',
        legal_hold: true,
        consent_active: true,
      },
      cases: [
        {
          case_id: '00000000-0000-0000-0000-000000000203',
          case_number_mask: 'LG-2024-***88',
          case_title: 'Article 82 GDPR Non-Material Damages Claim',
          case_type: 'Data Privacy',
          court_name: 'Landgericht Frankfurt am Main',
          jurisdiction: 'Hesse, Germany (EU)',
          filed_date: '2024-02-14',
          closed_date: null,
          status: 'open',
          outcome_category: 'Active Litigation',
          case_notes:
            'Seeking statutory compensation under GDPR Art. 82 following unauthorized third-party data exposure.',
          outcome_detail: 'Evidentiary brief submitted; legal hold active.',
        },
      ],
      consultations: [
        {
          consultation_id: '00000000-0000-0000-0000-000000000302',
          case_id: '00000000-0000-0000-0000-000000000203',
          consulted_at: '2024-01-25T14:30:00Z',
          duration_minutes: 30,
          notes: 'Verified 1-month Art. 12(3) DPO deadline expiry.',
          advice_given: 'Lodge Art. 77 supervisory complaint and parallel Art. 82 claim.',
        },
      ],
      documents: [],
      watermark_text: 'CONFIDENTIAL READ-ONLY | advisor@lexvault.example | SID:8f31a92c | 2026-12-08',
      read_only: true,
      response_ms: 118.0,
    },
    sampleSimilarCases: {
      source_case_id: '00000000-0000-0000-0000-000000000203',
      anonymized_query_used: 'Data Privacy Hesse Germany Article 82 GDPR non-material damages breach',
      disclaimer: 'AI output supports, but does not replace, professional legal judgment.',
      response_ms: 251.0,
      results: [
        {
          case_study_id: 'cs-eu-001',
          anonymized_title: 'Data Subject A v. Online Broker GmbH',
          summary:
            'Court assessed non-material damages under Art. 82 GDPR where loss of control over personal contact records was substantiated.',
          jurisdiction: 'EU / Germany',
          court: 'OLG Frankfurt',
          year: 2024,
          outcome: 'Statutory damages awarded for substantiated loss of data control.',
          relevance_reason: 'Matched GDPR Art. 82 & same jurisdiction',
          similarity_score: 0.94,
          source_type: 'public_judgment',
          neutral_citation: 'ECLI:DE:OLGHE:2024:0312',
          source_url: 'https://eur-lex.europa.eu/eli/reg/2016/679/oj',
        },
      ],
    },
  },
  {
    label: 'US Filing Cell (Federal / State)',
    complianceFramework: 'ABA Confidentiality, SOC 2 & HIPAA-aligned (us-east4)',
    defaultProblem:
      'Employer withheld overtime pay for 14 months despite non-exempt duties and terminated worker after wage inquiry.',
    revealedFields: {
      full_name: 'Jordan Carter',
      contact: 'jordan.carter@example.com | +1-212-555-0194',
      national_id: '***-**-4821',
    },
    history: {
      client: {
        client_id: '00000000-0000-0000-0000-000000000103',
        client_code: 'CL-US-00303',
        residency: 'US',
        filing_court: 'U.S. District Court, S.D.N.Y.',
        full_name_masked: '********ter',
        contact_masked: '********0194',
        national_id_masked: '*******4821',
        retention_until: '2034-09-01T00:00:00Z',
        legal_hold: false,
        consent_active: true,
      },
      cases: [
        {
          case_id: '00000000-0000-0000-0000-000000000204',
          case_number_mask: 'SDNY-2024-***11',
          case_title: 'FLSA Overtime Misclassification & Liquidated Damages',
          case_type: 'Employment',
          court_name: 'U.S. District Court, S.D.N.Y.',
          jurisdiction: 'New York, US',
          filed_date: '2024-03-10',
          closed_date: '2024-11-02',
          status: 'settled',
          outcome_category: 'Settled',
          case_notes:
            'Claimed unpaid overtime under 29 U.S.C. § 207 and statutory liquidated damages under § 216(b).',
          outcome_detail: 'Court-approved settlement including back wages and attorney fees.',
        },
      ],
      consultations: [],
      documents: [],
      watermark_text: 'CONFIDENTIAL READ-ONLY | advisor@lexvault.example | SID:8f31a92c | 2026-12-08',
      read_only: true,
      response_ms: 109.5,
    },
    sampleSimilarCases: {
      source_case_id: '00000000-0000-0000-0000-000000000204',
      anonymized_query_used: 'Employment New York US FLSA overtime misclassification 29 USC 207',
      disclaimer: 'AI output supports, but does not replace, professional legal judgment.',
      response_ms: 230.0,
      results: [
        {
          case_study_id: 'cs-us-001',
          anonymized_title: 'Worker Collective v. Logistics Group Inc.',
          summary:
            'Misclassified operations coordinators recovered unpaid overtime plus 100% liquidated damages under FLSA 29 U.S.C. §§ 207, 216(b).',
          jurisdiction: 'New York, US',
          court: 'U.S. District Court, S.D.N.Y.',
          year: 2023,
          outcome: 'Back wages + liquidated damages settlement approved.',
          relevance_reason: 'Matched FLSA 29 U.S.C. § 207 & S.D.N.Y. forum',
          similarity_score: 0.92,
          source_type: 'licensed_db',
          neutral_citation: '2023 WL 4189201 (S.D.N.Y.)',
          source_url: 'https://uscode.house.gov/view.xhtml?path=/prelim@title29/chapter8&edition=prelim',
        },
      ],
    },
  },
];
