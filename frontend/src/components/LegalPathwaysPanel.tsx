import React, { useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  CheckSquare,
  Clock,
  ExternalLink,
  Gavel,
  Landmark,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { PROBLEM_PRESETS } from '../data/previewData';
import { LegalPathwaysResponse, ResidencyRegion } from '../types/legal';

interface LegalPathwaysPanelProps {
  residency: ResidencyRegion;
  problemText: string;
  onProblemChange: (val: string) => void;
  pathways: LegalPathwaysResponse | null;
  loading: boolean;
  onAnalyze: (problem: string) => Promise<void>;
}

export const LegalPathwaysPanel: React.FC<LegalPathwaysPanelProps> = ({
  residency,
  problemText,
  onProblemChange,
  pathways,
  loading,
  onAnalyze,
}) => {
  const [selectedPreset, setSelectedPreset] = useState<string | null>(null);
  const presets = PROBLEM_PRESETS[residency];

  const handlePresetClick = async (label: string, prompt: string) => {
    setSelectedPreset(label);
    onProblemChange(prompt);
    await onAnalyze(prompt);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (problemText.trim().length < 10) return;
    await onAnalyze(problemText.trim());
  };

  return (
    <div className="space-y-6">
      {/* Customer Problem Intake Card */}
      <div className="relative overflow-hidden rounded-2xl border border-white/10 bg-gradient-to-br from-slate-900/95 via-slate-900/80 to-indigo-950/40 p-6 shadow-2xl shadow-black/40 backdrop-blur-xl">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-amber-400/25 bg-amber-500/10 px-3 py-1 text-xs font-medium text-amber-200">
              <Gavel className="h-3.5 w-3.5 text-amber-300" />
              Customer Problem & Statutory Filing Advisor
            </div>
            <h2 className="mt-3 text-xl font-semibold tracking-tight text-white">
              Identify Applicable Laws, Sections & Competent Filing Forum
            </h2>
            <p className="mt-1 text-sm text-slate-400">
              Describe the client&apos;s issue below. Sensitive PII is redacted before matching against verified{' '}
              <span className="font-semibold text-indigo-300">{residency}</span> statutory provisions.
            </p>
          </div>
        </div>

        {/* Quick-Pick Common Customer Problems */}
        <div className="mt-5">
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
            Common Customer Problems ({residency} Jurisdiction)
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {presets.map((preset) => {
              const active = selectedPreset === preset.label;
              return (
                <button
                  key={preset.label}
                  type="button"
                  onClick={() => handlePresetClick(preset.label, preset.prompt)}
                  className={`rounded-full border px-3 py-1.5 text-xs font-medium transition-all ${
                    active
                      ? 'border-indigo-400 bg-indigo-500/25 text-white shadow-sm shadow-indigo-500/20'
                      : 'border-white/10 bg-white/5 text-slate-300 hover:border-indigo-400/50 hover:bg-white/10 hover:text-white'
                  }`}
                >
                  {preset.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Problem Statement Form */}
        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          <textarea
            rows={3}
            value={problemText}
            onChange={(e) => {
              setSelectedPreset(null);
              onProblemChange(e.target.value);
            }}
            placeholder="Describe the customer's legal problem (e.g., unpaid wages, vendor SLA breach, cheque dishonour, data leak)..."
            className="w-full rounded-xl border border-white/10 bg-slate-950/80 p-3.5 text-sm text-slate-100 placeholder-slate-500 transition focus:border-indigo-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span className="inline-flex items-center gap-1.5 text-xs text-emerald-300/90">
              <ShieldCheck className="h-4 w-4" />
              Zero fabricated sections — returns only verified statutory links & forums
            </span>
            <button
              type="submit"
              disabled={loading || problemText.trim().length < 10}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-500 to-violet-600 px-5 py-2.5 text-xs font-semibold text-white shadow-lg shadow-indigo-500/25 transition hover:from-indigo-400 hover:to-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Sparkles className="h-4 w-4" />
              {loading ? 'Analyzing Applicable Statutes...' : 'Advise Laws & Filing Sections'}
            </button>
          </div>
        </form>
      </div>

      {/* Recommended Statutory Pathways */}
      {pathways && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 px-1">
            <h3 className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-slate-200">
              <BookOpen className="h-4 w-4 text-indigo-400" />
              Applicable Laws & Filing Sections ({pathways.recommended_pathways.length} Matched)
            </h3>
            <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 font-mono text-[11px] text-emerald-300">
              PII Redacted • {pathways.response_ms} ms
            </span>
          </div>

          <div className="grid grid-cols-1 gap-4">
            {pathways.recommended_pathways.map((item) => (
              <article
                key={item.provision_id}
                className="group rounded-2xl border border-white/10 bg-slate-900/75 p-5 shadow-lg transition hover:border-indigo-400/40"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-md bg-indigo-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-300">
                        {item.problem_category}
                      </span>
                      <span className="font-mono text-[11px] text-slate-400">
                        {item.provision_id}
                      </span>
                    </div>
                    <h4 className="mt-2 text-base font-semibold text-white">{item.act_name}</h4>
                    <p className="mt-1 rounded-lg border border-amber-400/20 bg-amber-500/10 px-3 py-1.5 font-mono text-xs font-medium text-amber-200">
                      {item.sections}
                    </p>
                  </div>

                  <div className="text-right">
                    <span className="inline-flex items-center rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1 text-xs font-semibold text-emerald-300">
                      {Math.round(item.relevance_score * 100)}% Match
                    </span>
                  </div>
                </div>

                <p className="mt-3 text-sm leading-relaxed text-slate-300">
                  {item.why_it_applies}
                </p>

                <div className="mt-4 grid grid-cols-1 gap-3 rounded-xl border border-white/5 bg-slate-950/70 p-3.5 sm:grid-cols-2">
                  <div className="flex items-start gap-2.5">
                    <Landmark className="mt-0.5 h-4 w-4 shrink-0 text-indigo-400" />
                    <div>
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                        Where to File (Forum / Court)
                      </div>
                      <div className="mt-0.5 text-xs text-slate-200">{item.filing_forum}</div>
                    </div>
                  </div>
                  <div className="flex items-start gap-2.5">
                    <Clock className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                    <div>
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                        Limitation / Statutory Window
                      </div>
                      <div className="mt-0.5 text-xs text-slate-200">{item.limitation_period}</div>
                    </div>
                  </div>
                </div>

                <div className="mt-4">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-200">
                    <CheckSquare className="h-3.5 w-3.5 text-emerald-400" />
                    Recommended Pre-Filing Steps
                  </div>
                  <ol className="mt-2 space-y-1.5 pl-4 text-xs text-slate-300">
                    {item.pre_filing_steps.map((step, i) => (
                      <li key={i} className="list-decimal">
                        {step}
                      </li>
                    ))}
                  </ol>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-white/10 pt-3 text-xs">
                  <span className="text-slate-400">Official Statutory Reference</span>
                  <a
                    href={item.official_source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 font-medium text-indigo-300 hover:text-indigo-200 hover:underline"
                  >
                    Verify Statute Text <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </article>
            ))}
          </div>

          <div className="flex items-start gap-2.5 rounded-xl border border-amber-500/25 bg-amber-500/10 p-3.5 text-xs text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
            <span>
              <strong>Legal Disclaimer:</strong> {pathways.disclaimer} Verify pecuniary/territorial jurisdiction and limitation dates before filing.
            </span>
          </div>
        </div>
      )}
    </div>
  );
};
