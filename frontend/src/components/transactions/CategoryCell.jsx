import { useState, useRef, useEffect } from "react";
import { ChevronDown, AlertTriangle } from "lucide-react";
import { updateCategory } from "../../api/client.js";

export default function CategoryCell({ txn, categories, onUpdated }) {
  const [open, setOpen]     = useState(false);
  const [saving, setSaving] = useState(false);
  const ref                 = useRef(null);

  // Close on outside click
  useEffect(() => {
    if (!open) return;
    const handler = e => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [open]);

  const handleSelect = async (catId) => {
    setOpen(false);
    setSaving(true);
    try {
      const updated = await updateCategory(txn.id, catId);
      onUpdated(updated);
    } finally {
      setSaving(false);
    }
  };

  const cat = txn.category;

  return (
    <td className="px-3 py-2 relative" ref={ref}>
      <button
        onClick={() => setOpen(o => !o)}
        className={`flex items-center gap-1.5 text-xs rounded px-2 py-1 transition-colors
          ${open ? "bg-bg-hover" : "hover:bg-bg-hover"}
          ${saving ? "opacity-50 cursor-wait" : "cursor-pointer"}`}
        disabled={saving}
      >
        {txn.is_flagged && !txn.manual_override && (
          <AlertTriangle size={11} className="text-neon-yellow shrink-0" title="Needs review" />
        )}
        {cat
          ? <><span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: cat.color }} /><span className="text-txt-secondary">{cat.name}</span></>
          : <span className="text-txt-muted italic">Uncategorized</span>
        }
        <ChevronDown size={10} className="text-txt-muted shrink-0" />
      </button>

      {open && (
        <div className="absolute z-40 left-0 mt-1 w-52 bg-bg-panel border border-bg-border rounded-lg shadow-xl py-1 max-h-64 overflow-auto fade-in">
          <button
            onClick={() => handleSelect(null)}
            className="flex items-center gap-2 w-full px-3 py-1.5 text-xs text-txt-muted hover:bg-bg-hover"
          >
            <span className="w-2 h-2 rounded-full bg-txt-muted" />
            Uncategorized
          </button>

          {/* Group by parent */}
          {Object.entries(
            categories.reduce((acc, c) => {
              const g = c.parent_category || "Other";
              if (!acc[g]) acc[g] = [];
              acc[g].push(c);
              return acc;
            }, {})
          ).map(([group, cats]) => (
            <div key={group}>
              <div className="px-3 py-1 text-[10px] text-txt-muted uppercase tracking-widest border-t border-bg-border mt-1 pt-1">
                {group}
              </div>
              {cats.map(c => (
                <button
                  key={c.id}
                  onClick={() => handleSelect(c.id)}
                  className={`flex items-center gap-2 w-full px-3 py-1.5 text-xs hover:bg-bg-hover
                    ${txn.category_id === c.id ? "text-txt-primary" : "text-txt-secondary"}`}
                >
                  <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: c.color }} />
                  {c.name}
                </button>
              ))}
            </div>
          ))}
        </div>
      )}
    </td>
  );
}
