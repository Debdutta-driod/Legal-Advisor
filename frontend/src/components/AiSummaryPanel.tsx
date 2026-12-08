import React, { useState } from 'react';
import { Bot, CheckCircle2, Lock, Send } from 'lucide-react';
import { StructuredAiResponse } from '../types/legal';

interface AiSummaryPanelProps {
  response: StructuredAiResponse | null;
  loading: boolean;
  onAsk: (question?: string) => Promise<void>;
}

export const AiSummaryPanel: React.FC<AiSummaryPanelProps> = ({
  response,
  loading,
  onAsk,
}) => {
  const [question, setQuestion] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await onAsk(question.trim() || undefined);
  };

  return (
    <div className="rounded-2xl border border-white/10 bg-slate-900/80 p-5 shadow-xl backdrop-blur-xl">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Bot className="h-5 w-5 text-indigo-400" />
          <h3 className="text-sm font-semibold text-white">Grounded AI History Assistant</h3>
        </div>
        <button
          type="button"
          onClick={() => onAsk(undefined)}
          disabled={loading}
          className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
        >
          {loading ? 'Summarizing...' : 'Summarize Full History'}
        </button>
      </div>

      <form onSubmit={handleSubmit} className="mt-3 flex gap-2">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a question grounded strictly in the shown history..."
          className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-medium text-slate-100 hover:bg-slate-700"
        >
          <Send className="h-3.5 w-3.5" /> Ask
        </button>
      </form>

      {response && (
        <div className="mt-4 space-y-3 text-xs">
          <div className="flex flex-wrap items-center gap-2 text-[11px] text-emerald-300">
            <span className="inline-flex items-center gap-1 rounded bg-emerald-950/60 px-2 py-0.5">
              <Lock className="h-3 w-3" /> PII Redacted Pre-LLM
            </span>
            <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-300">
              Vertex Region: {response.vertex_region} (ZDR)
            </span>
            <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-400">
              {response.response_ms} ms
            </span>
          </div>

          <div>
            <div className="font-semibold text-slate-200">Summary</div>
            <p className="mt-0.5 text-slate-300">{response.summary}</p>
          </div>

          {response.key_facts.length > 0 && (
            <div>
              <div className="font-semibold text-slate-200">Key Facts</div>
              <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-300">
                {response.key_facts.map((fact, idx) => (
                  <li key={idx}>{fact}</li>
                ))}
              </ul>
            </div>
          )}

          <div>
            <div className="font-semibold text-slate-200">Outcome & Relevance</div>
            <p className="mt-0.5 text-slate-300">{response.outcome}</p>
            <p className="mt-1 text-slate-400">{response.relevance}</p>
          </div>

          <div className="rounded border border-slate-800 bg-slate-950 p-2.5">
            <div className="flex items-center gap-1 font-semibold text-slate-200">
              <CheckCircle2 className="h-3.5 w-3.5 text-indigo-400" />
              Confidence & Sources Used
            </div>
            <p className="mt-1 text-slate-400">{response.confidence_note}</p>
            {response.sources_used.length > 0 && (
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {response.sources_used.map((src) => (
                  <span
                    key={src.record_id}
                    className="rounded border border-slate-700 bg-slate-900 px-2 py-0.5 font-mono text-[11px] text-indigo-300"
                  >
                    {src.record_type}: {src.label}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="rounded border border-amber-800/50 bg-amber-950/30 p-2 text-[11px] text-amber-200">
            {response.disclaimer}
          </div>
        </div>
      )}
    </div>
  );
};
