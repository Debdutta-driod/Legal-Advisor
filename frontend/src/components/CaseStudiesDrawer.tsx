import React from 'react';
import { ExternalLink, ShieldCheck, X } from 'lucide-react';
import { SimilarCaseStudiesResponse } from '../types/legal';

interface CaseStudiesDrawerProps {
  open: boolean;
  loading: boolean;
  data: SimilarCaseStudiesResponse | null;
  onClose: () => void;
}

const SOURCE_LABELS: Record<string, string> = {
  public_judgment: 'Public Court Judgment',
  licensed_db: 'Licensed Legal Database',
  anonymized_internal: 'Anonymized Internal Archive',
};

export const CaseStudiesDrawer: React.FC<CaseStudiesDrawerProps> = ({
  open,
  loading,
  data,
  onClose,
}) => {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm">
      <div className="h-full w-full max-w-xl overflow-y-auto border-l border-slate-800 bg-slate-950 p-6">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div>
            <h2 className="text-base font-semibold text-white">
              Similar Case Studies (Opt-In Top 5)
            </h2>
            <p className="text-xs text-slate-400">
              Strictly anonymized precedents — zero other client identifiers included
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {loading && (
          <div className="py-12 text-center text-sm text-slate-400">
            Scrubbing client PII and searching regional pgvector legal corpora...
          </div>
        )}

        {!loading && data && (
          <div className="mt-4 space-y-4">
            <div className="rounded-lg border border-emerald-800/50 bg-emerald-950/30 p-3 text-xs text-emerald-200">
              <div className="flex items-center gap-1.5 font-semibold">
                <ShieldCheck className="h-4 w-4" />
                Anonymized Search Query Sent ({data.response_ms} ms)
              </div>
              <p className="mt-1 font-mono text-[11px] text-emerald-300/90">
                {data.anonymized_query_used}
              </p>
            </div>

            {data.results.map((item, idx) => (
              <div
                key={item.case_study_id}
                className="rounded-xl border border-slate-800 bg-slate-900/70 p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded bg-indigo-950 px-2 py-0.5 text-[11px] font-medium text-indigo-300">
                    #{idx + 1} • {SOURCE_LABELS[item.source_type]}
                  </span>
                  <span className="font-mono text-xs text-slate-400">
                    Score: {item.similarity_score.toFixed(2)}
                  </span>
                </div>
                <h3 className="mt-2 text-sm font-semibold text-white">
                  {item.anonymized_title}
                </h3>
                <p className="text-xs text-slate-400">
                  {item.court} • {item.jurisdiction} • {item.year}
                </p>
                <p className="mt-2 text-xs leading-relaxed text-slate-300">{item.summary}</p>
                <div className="mt-2 space-y-1 text-xs">
                  <div>
                    <strong className="text-slate-200">Outcome:</strong>{' '}
                    <span className="text-slate-300">{item.outcome}</span>
                  </div>
                  <div>
                    <strong className="text-slate-200">Relevance:</strong>{' '}
                    <span className="text-slate-300">{item.relevance_reason}</span>
                  </div>
                </div>
                <div className="mt-3 flex items-center justify-between border-t border-slate-800 pt-2 text-xs">
                  <span className="font-mono text-slate-300">{item.neutral_citation}</span>
                  <a
                    href={item.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-indigo-400 hover:underline"
                  >
                    Verify Source <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              </div>
            ))}

            <div className="rounded border border-amber-800/50 bg-amber-950/30 p-3 text-xs text-amber-200">
              {data.disclaimer}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
