import { useEffect, useState } from "react";
import { Sparkles, Loader } from "lucide-react";
import { getNarrative } from "../../api/client.js";

export default function Commentary({ month, year, owner }) {
  const [narrative, setNarrative] = useState("");
  const [loading, setLoading]     = useState(true);

  useEffect(() => {
    setLoading(true);
    const params = { month, year };
    if (owner) params.owner = owner;
    getNarrative(params)
      .then(d => setNarrative(d.narrative || ""))
      .finally(() => setLoading(false));
  }, [month, year, owner]);

  return (
    <div className="bg-bg-card border border-bg-border rounded-lg p-4 h-full">
      <div className="flex items-center gap-2 mb-3">
        <Sparkles size={14} className="text-neon-blue" />
        <h3 className="text-xs font-semibold uppercase tracking-widest text-txt-secondary">
          AI Summary
        </h3>
      </div>

      {loading ? (
        <div className="flex items-center gap-2 text-xs text-txt-muted">
          <Loader size={13} className="animate-spin" /> Generating…
        </div>
      ) : !narrative ? (
        <p className="text-xs text-txt-muted">No data for this period. Upload a statement to generate a summary.</p>
      ) : (
        <p className="text-xs text-txt-secondary leading-relaxed">{narrative}</p>
      )}
    </div>
  );
}
