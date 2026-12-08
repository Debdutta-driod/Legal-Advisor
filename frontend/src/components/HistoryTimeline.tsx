import React from 'react';
import { Calendar, FileText, Scale, Search, Sparkles } from 'lucide-react';
import { ConsultationItem, DocumentListItem, TimelineCaseItem } from '../types/legal';

interface HistoryTimelineProps {
  cases: TimelineCaseItem[];
  consultations: ConsultationItem[];
  documents: DocumentListItem[];
  searchQuery: string;
  onSearchChange: (val: string) => void;
  caseTypeFilter: string;
  onCaseTypeChange: (val: string) => void;
  statusFilter: string;
  onStatusChange: (val: string) => void;
  onFindSimilarCases: (c: TimelineCaseItem) => void;
  onViewDocument: (doc: DocumentListItem) => void;
}

export const HistoryTimeline: React.FC<HistoryTimelineProps> = ({
  cases,
  consultations,
  documents,
  searchQuery,
  onSearchChange,
  caseTypeFilter,
  onCaseTypeChange,
  statusFilter,
  onStatusChange,
  onFindSimilarCases,
  onViewDocument,
}) => {
  return (
    <div
      className="protected-surface space-y-5"
      onCopy={(e) => e.preventDefault()}
      onContextMenu={(e) => e.preventDefault()}
    >
      {/* Search & Filter Bar */}
      <div className="grid grid-cols-1 gap-3 rounded-2xl border border-white/10 bg-slate-900/75 p-4 backdrop-blur-xl md:grid-cols-3">
        <div className="relative">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search cases, notes, courts..."
            className="w-full rounded-xl border border-white/10 bg-slate-950/80 py-2 pl-9 pr-3 text-sm text-slate-100 placeholder-slate-500 focus:border-indigo-400 focus:outline-none"
          />
        </div>
        <select
          value={caseTypeFilter}
          onChange={(e) => onCaseTypeChange(e.target.value)}
          className="rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2 text-sm text-slate-100 focus:border-indigo-400 focus:outline-none"
        >
          <option value="">All Case Types</option>
          <option value="Contract Dispute">Contract Dispute</option>
          <option value="Consumer / Commercial">Consumer / Commercial</option>
          <option value="Data Privacy">Data Privacy</option>
          <option value="Employment">Employment</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => onStatusChange(e.target.value)}
          className="rounded-xl border border-white/10 bg-slate-950/80 px-3 py-2 text-sm text-slate-100 focus:border-indigo-400 focus:outline-none"
        >
          <option value="">All Statuses</option>
          <option value="open">Open</option>
          <option value="settled">Settled</option>
          <option value="closed">Closed</option>
          <option value="appealed">Appealed</option>
        </select>
      </div>

      {/* Cases Timeline */}
      <div className="space-y-4">
        <h3 className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-slate-300">
          <Scale className="h-4 w-4 text-indigo-400" />
          Case History Timeline (Read-Only)
        </h3>
        {cases.map((c) => {
          const relatedDocs = documents.filter((d) => d.case_id === c.case_id);
          const relatedCons = consultations.filter((cons) => cons.case_id === c.case_id);

          return (
            <div
              key={c.case_id}
              className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 shadow-sm"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2 text-xs text-slate-400">
                    <span className="font-mono text-indigo-300">{c.case_number_mask}</span>
                    <span>•</span>
                    <span>{c.case_type}</span>
                    <span>•</span>
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="h-3 w-3" /> {c.filed_date}
                    </span>
                  </div>
                  <h4 className="mt-1 text-base font-semibold text-white">{c.case_title}</h4>
                  <p className="text-xs text-slate-400">
                    {c.court_name} ({c.jurisdiction})
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <span className="rounded-full border border-emerald-700/60 bg-emerald-950/60 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
                    {c.status.toUpperCase()} — {c.outcome_category}
                  </span>
                  <button
                    type="button"
                    onClick={() => onFindSimilarCases(c)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-500/40 bg-indigo-600/20 px-3 py-1.5 text-xs font-semibold text-indigo-200 hover:bg-indigo-600/35"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    Find Similar Cases
                  </button>
                </div>
              </div>

              <p className="mt-3 text-sm leading-relaxed text-slate-300">{c.case_notes}</p>
              <p className="mt-2 rounded bg-slate-950/80 px-3 py-2 text-xs text-slate-300">
                <strong className="text-slate-200">Outcome Detail:</strong> {c.outcome_detail}
              </p>

              {/* Consultations */}
              {relatedCons.length > 0 && (
                <div className="mt-3 border-t border-slate-800 pt-3">
                  <p className="text-xs font-semibold text-slate-400">Consultations</p>
                  <ul className="mt-1.5 space-y-1.5">
                    {relatedCons.map((cons) => (
                      <li key={cons.consultation_id} className="text-xs text-slate-300">
                        <span className="font-mono text-slate-400">
                          [{cons.consulted_at.slice(0, 10)}]
                        </span>{' '}
                        {cons.notes} — <em>Advice: {cons.advice_given}</em>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Documents (Single-document view only; bulk download prohibited) */}
              {relatedDocs.length > 0 && (
                <div className="mt-3 border-t border-slate-800 pt-3">
                  <p className="text-xs font-semibold text-slate-400">
                    Documents (Single-Document View Only — Bulk Export Disabled)
                  </p>
                  <div className="mt-1.5 flex flex-wrap gap-2">
                    {relatedDocs.map((doc) => (
                      <button
                        key={doc.document_id}
                        type="button"
                        onClick={() => onViewDocument(doc)}
                        className="inline-flex items-center gap-1.5 rounded border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-200 hover:border-indigo-500"
                      >
                        <FileText className="h-3.5 w-3.5 text-indigo-400" />
                        {doc.doc_type}: {doc.title}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
