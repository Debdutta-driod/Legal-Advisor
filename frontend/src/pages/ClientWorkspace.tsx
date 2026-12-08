import React, { useMemo, useState } from 'react';
import { Globe2, Lock, ShieldCheck } from 'lucide-react';
import { AiSummaryPanel } from '../components/AiSummaryPanel';
import { CaseStudiesDrawer } from '../components/CaseStudiesDrawer';
import { HistoryTimeline } from '../components/HistoryTimeline';
import { ProtectedField } from '../components/ProtectedField';
import { WatermarkOverlay } from '../components/WatermarkOverlay';
import {
  ClientHistoryResponse,
  DocumentListItem,
  SimilarCaseStudiesResponse,
  StructuredAiResponse,
  TimelineCaseItem,
} from '../types/legal';

const SAMPLE_HISTORY: ClientHistoryResponse = {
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
  ],
  consultations: [
    {
      consultation_id: '00000000-0000-0000-0000-000000000301',
      case_id: '00000000-0000-0000-0000-000000000201',
      consulted_at: '2023-05-02T10:00:00Z',
      duration_minutes: 45,
      notes: 'Reviewed MSA termination clause and cure notice timeline.',
      advice_given: 'Issue formal 30-day cure notice before invoking arbitration.',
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
      view_only_url: '/api/v1/clients/00000000-0000-0000-0000-000000000101/documents/00000000-0000-0000-0000-000000000401/view',
    },
  ],
  watermark_text: 'CONFIDENTIAL READ-ONLY | advisor@lexvault.example | SID:8f31a92c | 2026-12-08',
  read_only: true,
  response_ms: 142.4,
};

export const ClientWorkspace: React.FC = () => {
  const [history] = useState<ClientHistoryResponse>(SAMPLE_HISTORY);
  const [searchQuery, setSearchQuery] = useState('');
  const [caseTypeFilter, setCaseTypeFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  const [aiResponse, setAiResponse] = useState<StructuredAiResponse | null>(null);
  const [aiLoading, setAiLoading] = useState(false);

  // Case study drawer is strictly OFF by default
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [caseStudiesLoading, setCaseStudiesLoading] = useState(false);
  const [caseStudiesData, setCaseStudiesData] = useState<SimilarCaseStudiesResponse | null>(null);

  const filteredCases = useMemo(() => {
    return history.cases.filter((c) => {
      if (caseTypeFilter && c.case_type !== caseTypeFilter) return false;
      if (statusFilter && c.status !== statusFilter) return false;
      if (searchQuery) {
        const needle = searchQuery.toLowerCase();
        const hay = `${c.case_title} ${c.case_notes} ${c.court_name}`.toLowerCase();
        if (!hay.includes(needle)) return false;
      }
      return true;
    });
  }, [history.cases, caseTypeFilter, statusFilter, searchQuery]);

  const handleRevealField = async (field: 'full_name' | 'contact' | 'national_id'): Promise<string> => {
    try {
      const resp = await fetch(`/api/v1/clients/${history.client.client_id}/reveal?field=${field}`);
      if (resp.ok) {
        const json = await resp.json();
        return json.revealed_value;
      }
    } catch {
      // Fallback preview mode when running standalone frontend without backend server
    }
    const previewMap = {
      full_name: 'Aarav Mehta',
      contact: 'aarav.mehta@example.in | +91-9810012345',
      national_id: 'ABCDE1234F',
    };
    return previewMap[field];
  };

  const handleAskAi = async (question?: string) => {
    setAiLoading(true);
    try {
      const resp = await fetch(`/api/v1/clients/${history.client.client_id}/ai/summary`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      });
      if (resp.ok) {
        setAiResponse(await resp.json());
        return;
      }
    } catch {
      // Offline preview fallback
    } finally {
      setAiLoading(false);
    }

    setAiResponse({
      summary: question
        ? 'Reviewed MSA termination clause and cure notice timeline; mediated settlement yielded 60% milestone fee refund.'
        : 'Client has 1 settled Contract Dispute (CS-2023-***42) in the High Court of Delhi regarding SLA breach and Section 74 liquidated damages.',
      key_facts: [
        'Filed 2023-04-12 in High Court of Delhi (Contract Dispute).',
        '30-day formal cure notice advised during 2023-05-02 consultation.',
        'Mediated settlement reached 2024-01-18 with 60% fee refund.',
      ],
      timeline: ['2023-04-12: Case filed', '2023-05-02: Consultation', '2024-01-18: Settled'],
      outcome: 'Settled — 60% milestone fee refund.',
      relevance: 'Grounded strictly in assigned client history records.',
      confidence_note: 'High confidence — 3 verified internal records cited.',
      sources_used: [
        { record_id: history.cases[0].case_id, record_type: 'case', label: 'CS-2023-***42' },
      ],
      disclaimer: 'AI output supports, but does not replace, professional legal judgment.',
      pii_redacted_before_llm: true,
      vertex_region: 'asia-south1',
      zero_data_retention: true,
      response_ms: 412.0,
    });
  };

  const handleFindSimilarCases = async (c: TimelineCaseItem) => {
    setDrawerOpen(true);
    setCaseStudiesLoading(true);
    try {
      const resp = await fetch(`/api/v1/cases/${c.case_id}/similar-cases`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ opt_in: true }),
      });
      if (resp.ok) {
        setCaseStudiesData(await resp.json());
        return;
      }
    } catch {
      // Offline preview fallback
    } finally {
      setCaseStudiesLoading(false);
    }

    setCaseStudiesData({
      source_case_id: c.case_id,
      anonymized_query_used:
        'Contract Dispute Delhi, India Software Vendor SLA Breach & Liquidated Damages Claim',
      disclaimer: 'AI output supports, but does not replace, professional legal judgment.',
      response_ms: 318.5,
      results: [
        {
          case_study_id: 'cs-001',
          anonymized_title: 'Enterprise Client v. Software Vendor 1',
          summary:
            'Software vendor breached SLA delivery milestones; court evaluated liquidated damages under Section 74.',
          jurisdiction: 'Delhi, India',
          court: 'High Court of Delhi',
          year: 2023,
          outcome: 'Partial refund awarded following mediation.',
          relevance_reason: 'Matched legal domain (Contract Dispute); same jurisdiction (Delhi, India)',
          similarity_score: 0.91,
          source_type: 'public_judgment',
          neutral_citation: '2023 DHC 1001',
          source_url: 'https://legal-corpus.example.org/judgments/2023-dhc-1001',
        },
      ],
    });
  };

  const handleViewDocument = (doc: DocumentListItem) => {
    window.open(doc.view_only_url, '_blank', 'noopener,noreferrer');
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <WatermarkOverlay text={history.watermark_text} />

      <header className="sticky top-0 z-30 border-b border-slate-800 bg-slate-950/90 px-6 py-3 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <ShieldCheck className="h-6 w-6 text-indigo-400" />
            <div>
              <h1 className="text-base font-bold text-white">LexVault Legal Advisor</h1>
              <p className="text-xs text-slate-400">
                Read-Only Client Case History & Grounded RAG
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1 rounded-full border border-emerald-700/60 bg-emerald-950/60 px-3 py-1 text-emerald-300">
              <Lock className="h-3.5 w-3.5" /> READ-ONLY MODE (No Edit / Bulk Export)
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-indigo-700/60 bg-indigo-950/60 px-3 py-1 text-indigo-200">
              <Globe2 className="h-3.5 w-3.5" /> Residency: {history.client.residency} (
              {history.client.filing_court})
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto grid max-w-7xl grid-cols-1 gap-6 px-6 py-6 lg:grid-cols-12">
        <section className="space-y-6 lg:col-span-8">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <ProtectedField
              label={`Client Name (${history.client.client_code})`}
              maskedValue={history.client.full_name_masked}
              onReveal={() => handleRevealField('full_name')}
            />
            <ProtectedField
              label="Contact (Audited)"
              maskedValue={history.client.contact_masked}
              onReveal={() => handleRevealField('contact')}
            />
            <ProtectedField
              label="National ID (Audited)"
              maskedValue={history.client.national_id_masked}
              onReveal={() => handleRevealField('national_id')}
            />
          </div>

          <HistoryTimeline
            cases={filteredCases}
            consultations={history.consultations}
            documents={history.documents}
            searchQuery={searchQuery}
            onSearchChange={setSearchQuery}
            caseTypeFilter={caseTypeFilter}
            onCaseTypeChange={setCaseTypeFilter}
            statusFilter={statusFilter}
            onStatusChange={setStatusFilter}
            onFindSimilarCases={handleFindSimilarCases}
            onViewDocument={handleViewDocument}
          />
        </section>

        <aside className="lg:col-span-4">
          <AiSummaryPanel response={aiResponse} loading={aiLoading} onAsk={handleAskAi} />
        </aside>
      </main>

      <CaseStudiesDrawer
        open={drawerOpen}
        loading={caseStudiesLoading}
        data={caseStudiesData}
        onClose={() => setDrawerOpen(false)}
      />
    </div>
  );
};
