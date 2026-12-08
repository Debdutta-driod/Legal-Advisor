import React, { useMemo, useState } from 'react';
import {
  FileText,
  FolderClock,
  Gavel,
  Globe2,
  Lock,
  ShieldCheck,
  UserCheck,
} from 'lucide-react';
import { AiSummaryPanel } from '../components/AiSummaryPanel';
import { CaseStudiesDrawer } from '../components/CaseStudiesDrawer';
import { HistoryTimeline } from '../components/HistoryTimeline';
import { LegalPathwaysPanel } from '../components/LegalPathwaysPanel';
import { ProtectedField } from '../components/ProtectedField';
import { WatermarkOverlay } from '../components/WatermarkOverlay';
import { matchLocalStatutes, PREVIEW_CLIENTS } from '../data/previewData';
import {
  DocumentListItem,
  LegalPathwaysResponse,
  SimilarCaseStudiesResponse,
  StructuredAiResponse,
  TimelineCaseItem,
} from '../types/legal';

export const ClientWorkspace: React.FC = () => {
  const [selectedIdx, setSelectedIdx] = useState(0);
  const activeBundle = PREVIEW_CLIENTS[selectedIdx];
  const history = activeBundle.history;

  const [activeTab, setActiveTab] = useState<'pathways' | 'history'>('pathways');

  // Customer Problem & Statutory Pathways state
  const [problemText, setProblemText] = useState(activeBundle.defaultProblem);
  const [pathwaysLoading, setPathwaysLoading] = useState(false);
  const [pathways, setPathways] = useState<LegalPathwaysResponse | null>(() => ({
    residency: activeBundle.history.client.residency,
    sanitized_problem_summary: activeBundle.defaultProblem,
    recommended_pathways: matchLocalStatutes(
      activeBundle.defaultProblem,
      activeBundle.history.client.residency
    ),
    disclaimer: 'AI output supports, but does not replace, professional legal judgment.',
    pii_redacted: true,
    response_ms: 18.4,
  }));

  // Case history filters
  const [searchQuery, setSearchQuery] = useState('');
  const [caseTypeFilter, setCaseTypeFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  // Grounded AI Summary
  const [aiResponse, setAiResponse] = useState<StructuredAiResponse | null>(null);
  const [aiLoading, setAiLoading] = useState(false);

  // Similar case studies drawer (OFF by default)
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [caseStudiesLoading, setCaseStudiesLoading] = useState(false);
  const [caseStudiesData, setCaseStudiesData] = useState<SimilarCaseStudiesResponse | null>(null);

  const handleSelectClient = (idx: number) => {
    const next = PREVIEW_CLIENTS[idx];
    setSelectedIdx(idx);
    setProblemText(next.defaultProblem);
    setAiResponse(null);
    setSearchQuery('');
    setCaseTypeFilter('');
    setStatusFilter('');
    setPathways({
      residency: next.history.client.residency,
      sanitized_problem_summary: next.defaultProblem,
      recommended_pathways: matchLocalStatutes(
        next.defaultProblem,
        next.history.client.residency
      ),
      disclaimer: 'AI output supports, but does not replace, professional legal judgment.',
      pii_redacted: true,
      response_ms: 14.2,
    });
  };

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

  const handleAnalyzePathways = async (problem: string) => {
    setPathwaysLoading(true);
    try {
      const resp = await fetch(`/api/v1/clients/${history.client.client_id}/ai/legal-pathways`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ problem_description: problem }),
      });
      if (resp.ok) {
        setPathways(await resp.json());
        return;
      }
    } catch {
      // Static GitHub Pages preview fallback
    } finally {
      setPathwaysLoading(false);
    }

    setPathways({
      residency: history.client.residency,
      sanitized_problem_summary: problem,
      recommended_pathways: matchLocalStatutes(problem, history.client.residency),
      disclaimer: 'AI output supports, but does not replace, professional legal judgment.',
      pii_redacted: true,
      response_ms: 19.6,
    });
  };

  const handleRevealField = async (
    field: 'full_name' | 'contact' | 'national_id'
  ): Promise<string> => {
    try {
      const resp = await fetch(`/api/v1/clients/${history.client.client_id}/reveal?field=${field}`);
      if (resp.ok) {
        const json = await resp.json();
        return json.revealed_value;
      }
    } catch {
      // Static preview fallback
    }
    return activeBundle.revealedFields[field];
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
      // Static preview fallback
    } finally {
      setAiLoading(false);
    }

    const firstCase = history.cases[0];
    setAiResponse({
      summary: question
        ? firstCase
          ? `Grounded in ${firstCase.case_number_mask}: ${firstCase.case_notes} Outcome: ${firstCase.outcome_detail}`
          : 'Not found in the records.'
        : `Client (${history.client.client_code}) has ${history.cases.length} matter(s) under ${history.client.filing_court}. Latest: ${firstCase.case_title} (${firstCase.status}).`,
      key_facts: history.cases.map(
        (c) => `[${c.filed_date}] ${c.case_number_mask} (${c.case_type}) — ${c.case_title}`
      ),
      timeline: history.cases.map((c) => `${c.filed_date}: ${c.case_title} [${c.status}]`),
      outcome: firstCase ? `${firstCase.outcome_category} — ${firstCase.outcome_detail}` : 'N/A',
      relevance: 'Strictly grounded in retrieved assigned client records (zero external fabrication).',
      confidence_note: `High confidence — grounded in ${history.cases.length} case(s) and ${history.consultations.length} consultation(s).`,
      sources_used: history.cases.map((c) => ({
        record_id: c.case_id,
        record_type: 'case',
        label: `${c.case_number_mask} (${c.case_type})`,
      })),
      disclaimer: 'AI output supports, but does not replace, professional legal judgment.',
      pii_redacted_before_llm: true,
      vertex_region:
        history.client.residency === 'IN'
          ? 'asia-south1'
          : history.client.residency === 'EU'
            ? 'europe-west3'
            : 'us-east4',
      zero_data_retention: true,
      response_ms: 214.0,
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
      // Static preview fallback
    } finally {
      setCaseStudiesLoading(false);
    }

    setCaseStudiesData(activeBundle.sampleSimilarCases);
  };

  const handleViewDocument = (doc: DocumentListItem) => {
    window.open(doc.view_only_url, '_blank', 'noopener,noreferrer');
  };

  return (
    <div className="relative min-h-screen overflow-x-hidden bg-slate-950 text-slate-100">
      {/* Subtle Ambient Backdrop */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 bg-[radial-gradient(ellipse_at_top_left,_rgba(79,70,229,0.16),_transparent_50%),radial-gradient(ellipse_at_bottom_right,_rgba(245,158,11,0.08),_transparent_50%)]"
      />
      <WatermarkOverlay text={history.watermark_text} />

      {/* Top Navigation Bar */}
      <header className="sticky top-0 z-30 border-b border-white/10 bg-slate-950/80 px-6 py-3.5 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 shadow-lg shadow-indigo-500/25">
              <ShieldCheck className="h-5 w-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-bold tracking-tight text-white">LexVault</h1>
                <span className="rounded-md border border-indigo-400/30 bg-indigo-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-indigo-200">
                  Legal Advisor
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Customer Filing Pathways • Read-Only Case History • Grounded RAG
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 font-medium text-emerald-300">
              <Lock className="h-3.5 w-3.5" /> Read-Only & Audited
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-3 py-1 font-medium text-indigo-200">
              <Globe2 className="h-3.5 w-3.5" /> {activeBundle.complianceFramework}
            </span>
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto max-w-7xl space-y-6 px-6 py-6">
        {/* Assigned Client Switcher + Masked PII Strip */}
        <section className="rounded-2xl border border-white/10 bg-slate-900/60 p-4 backdrop-blur-xl">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-3.5">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
              <UserCheck className="h-4 w-4 text-indigo-400" />
              Assigned Client & Jurisdiction Cell
            </div>
            <div className="flex flex-wrap gap-2">
              {PREVIEW_CLIENTS.map((item, idx) => (
                <button
                  key={item.history.client.client_id}
                  type="button"
                  onClick={() => handleSelectClient(idx)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                    selectedIdx === idx
                      ? 'border-indigo-400 bg-indigo-500/20 text-white'
                      : 'border-white/10 bg-white/5 text-slate-400 hover:text-white'
                  }`}
                >
                  {item.history.client.residency} • {item.history.client.client_code}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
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
            <div className="rounded-xl border border-white/10 bg-slate-950/60 p-3">
              <div className="text-xs text-slate-400">Filing Court & Governance</div>
              <div className="mt-1 text-sm font-medium text-white">
                {history.client.filing_court}
              </div>
              <div className="mt-1 flex items-center gap-2 text-[11px]">
                <span className="text-emerald-300">Consent Active</span>
                <span className="text-slate-600">•</span>
                <span className={history.client.legal_hold ? 'text-amber-300' : 'text-slate-400'}>
                  {history.client.legal_hold ? 'Legal Hold ON' : 'No Legal Hold'}
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* Main Workspace Split */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <section className="space-y-5 lg:col-span-8">
            {/* Workspace Mode Tabs */}
            <div className="inline-flex rounded-xl border border-white/10 bg-slate-900/80 p-1">
              <button
                type="button"
                onClick={() => setActiveTab('pathways')}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold transition ${
                  activeTab === 'pathways'
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <Gavel className="h-3.5 w-3.5" />
                Customer Problem & Filing Laws
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('history')}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold transition ${
                  activeTab === 'history'
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <FolderClock className="h-3.5 w-3.5" />
                Past Case History ({history.cases.length})
              </button>
              <span className="hidden items-center gap-1.5 px-3 text-xs text-slate-400 sm:inline-flex">
                <FileText className="h-3.5 w-3.5" />
                {history.documents.length} Doc(s)
              </span>
            </div>

            {activeTab === 'pathways' ? (
              <LegalPathwaysPanel
                residency={history.client.residency}
                problemText={problemText}
                onProblemChange={setProblemText}
                pathways={pathways}
                loading={pathwaysLoading}
                onAnalyze={handleAnalyzePathways}
              />
            ) : (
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
            )}
          </section>

          <aside className="lg:col-span-4">
            <div className="sticky top-24">
              <AiSummaryPanel response={aiResponse} loading={aiLoading} onAsk={handleAskAi} />
            </div>
          </aside>
        </div>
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
