import React, { useEffect, useState } from 'react';
import { Eye, EyeOff, ShieldAlert } from 'lucide-react';

interface ProtectedFieldProps {
  label: string;
  maskedValue: string;
  onReveal: () => Promise<string>;
}

export const ProtectedField: React.FC<ProtectedFieldProps> = ({
  label,
  maskedValue,
  onReveal,
}) => {
  const [revealed, setRevealed] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Auto-remask sensitive PII after 15 seconds
  useEffect(() => {
    if (!revealed) return;
    const timer = setTimeout(() => setRevealed(null), 15000);
    return () => clearTimeout(timer);
  }, [revealed]);

  const handleToggle = async () => {
    if (revealed) {
      setRevealed(null);
      return;
    }
    setLoading(true);
    try {
      const value = await onReveal();
      setRevealed(value);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="protected-surface rounded-lg border border-slate-800 bg-slate-900/70 p-3"
      onCopy={(e) => e.preventDefault()}
    >
      <div className="flex items-center justify-between text-xs text-slate-400">
        <span>{label}</span>
        <button
          type="button"
          onClick={handleToggle}
          disabled={loading}
          className="inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium text-amber-300 hover:bg-amber-950/50"
          title="Every reveal is recorded in the immutable audit log"
        >
          {revealed ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
          {loading ? 'Auditing...' : revealed ? 'Mask' : 'Reveal (Audited)'}
        </button>
      </div>
      <div className="mt-1 font-mono text-sm text-slate-100">
        {revealed ?? maskedValue}
      </div>
      {revealed && (
        <div className="mt-1 flex items-center gap-1 text-[11px] text-amber-400">
          <ShieldAlert className="h-3 w-3" />
          Audit logged; auto-masks in 15s
        </div>
      )}
    </div>
  );
};
