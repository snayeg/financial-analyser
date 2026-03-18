import { useState, useEffect } from "react";
import { Repeat } from "lucide-react";
import { fmtCurrency } from "../../utils/fmt.js";
import { getRecurring } from "../../api/client.js";

export default function FixedVsVariable({ month, year, owner }) {
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab]         = useState("fixed"); // 'fixed' | 'variable'

  useEffect(() => {
    setLoading(true);
    const params = { month, year };
    if (owner) params.owner = owner;
    getRecurring(params)
      .then(setData)
      .finally(() => setLoading(false));
  }, [month, year, owner]);

  const total = data ? data.fixed_total + data.variable_total : 0;
  const fixedPct    = total > 0 ? (data.fixed_total / total) * 100 : 0;
  const variablePct = total > 0 ? (data.variable_total / total) * 100 : 0;

  const items = tab === "fixed" ? data?.fixed_items : data?.variable_items;

  return (
    <div className="bg-bg-card border border-bg-border rounded-lg p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-xs font-semibold uppercase tracking-widest text-txt-secondary flex items-center gap-1.5">
          <Repeat size={12} className="text-txt-muted" />
          Fixed vs Variable
        </h3>
        {!loading && data && total === 0 && (
          <span className="text-[10px] text-txt-muted">Upload 3+ months to detect</span>
        )}
      </div>

      {loading ? (
        <div className="space-y-2">
          {Array(4).fill(0).map((_, i) => (
            <div key={i} className="h-5 bg-bg-hover rounded animate-pulse" />
          ))}
        </div>
      ) : !data || total === 0 ? (
        <p className="text-xs text-txt-muted py-4 text-center">
          No recurring expenses detected yet.
        </p>
      ) : (
        <>
          {/* Summary row */}
          <div className="grid grid-cols-2 gap-2 mb-3">
            <div className="bg-bg-panel rounded p-2">
              <div className="text-[10px] text-txt-muted uppercase tracking-wider mb-0.5">Fixed</div>
              <div className="font-mono text-sm text-neon-red">{fmtCurrency(data.fixed_total, 0)}</div>
              <div className="text-[10px] text-txt-muted">{fixedPct.toFixed(0)}% of recurring</div>
            </div>
            <div className="bg-bg-panel rounded p-2">
              <div className="text-[10px] text-txt-muted uppercase tracking-wider mb-0.5">Variable</div>
              <div className="font-mono text-sm text-neon-yellow">{fmtCurrency(data.variable_total, 0)}</div>
              <div className="text-[10px] text-txt-muted">{variablePct.toFixed(0)}% of recurring</div>
            </div>
          </div>

          {/* Stacked bar */}
          <div className="flex h-1.5 rounded-full overflow-hidden mb-3">
            <div className="bg-neon-red/70 transition-all" style={{ width: `${fixedPct}%` }} />
            <div className="bg-neon-yellow/70 transition-all" style={{ width: `${variablePct}%` }} />
          </div>

          {/* Tab toggle */}
          <div className="flex gap-1 mb-2">
            {["fixed", "variable"].map(t => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`text-[10px] px-2 py-0.5 rounded capitalize transition-colors ${
                  tab === t
                    ? "bg-bg-hover text-txt-primary"
                    : "text-txt-muted hover:text-txt-secondary"
                }`}
              >
                {t}
              </button>
            ))}
          </div>

          {/* Item list */}
          <div className="space-y-1 max-h-36 overflow-y-auto">
            {(items || []).length === 0 ? (
              <p className="text-[10px] text-txt-muted">None this month.</p>
            ) : (
              (items || []).map((item, i) => (
                <div key={i} className="flex items-center gap-2">
                  <span
                    className="shrink-0 w-1.5 h-1.5 rounded-full"
                    style={{ backgroundColor: tab === "fixed" ? "var(--neon-red)" : "var(--neon-yellow)" }}
                  />
                  <span className="text-xs text-txt-secondary flex-1 truncate" title={item.description}>
                    {item.description}
                  </span>
                  <span className="font-mono text-xs text-txt-primary shrink-0">
                    {fmtCurrency(item.total, 0)}
                  </span>
                </div>
              ))
            )}
          </div>
        </>
      )}
    </div>
  );
}
