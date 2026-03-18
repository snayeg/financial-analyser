import { useState, useRef, useEffect } from "react";
import { Pencil, Check, X } from "lucide-react";
import { updateMerchant } from "../../api/client.js";

export default function MerchantCell({ txn, onUpdated }) {
  const [editing, setEditing] = useState(false);
  const [value, setValue]     = useState(txn.merchant || "");
  const [saving, setSaving]   = useState(false);
  const inputRef              = useRef(null);

  useEffect(() => {
    if (editing) inputRef.current?.select();
  }, [editing]);

  // Keep in sync if parent updates the txn
  useEffect(() => {
    if (!editing) setValue(txn.merchant || "");
  }, [txn.merchant, editing]);

  const save = async () => {
    setSaving(true);
    try {
      const updated = await updateMerchant(txn.id, value.trim() || null);
      onUpdated(updated);
      setEditing(false);
    } finally {
      setSaving(false);
    }
  };

  const cancel = () => {
    setValue(txn.merchant || "");
    setEditing(false);
  };

  const handleKey = (e) => {
    if (e.key === "Enter")  save();
    if (e.key === "Escape") cancel();
  };

  if (editing) {
    return (
      <td className="px-3 py-1.5">
        <div className="flex items-center gap-1">
          <input
            ref={inputRef}
            value={value}
            onChange={e => setValue(e.target.value)}
            onKeyDown={handleKey}
            disabled={saving}
            className="bg-bg-hover border border-neon-green/40 rounded px-2 py-0.5 text-xs text-txt-primary focus:outline-none focus:border-neon-green w-36"
          />
          <button onClick={save} disabled={saving} className="text-neon-green hover:opacity-70 shrink-0">
            <Check size={11} />
          </button>
          <button onClick={cancel} disabled={saving} className="text-txt-muted hover:text-txt-primary shrink-0">
            <X size={11} />
          </button>
        </div>
      </td>
    );
  }

  return (
    <td className="px-3 py-2 max-w-[160px]">
      <button
        onClick={() => setEditing(true)}
        className="group flex items-center gap-1.5 text-xs text-txt-secondary hover:text-txt-primary truncate w-full text-left"
        title={txn.merchant || txn.description}
      >
        <span className="truncate">{txn.merchant || <span className="text-txt-muted italic">—</span>}</span>
        <Pencil size={9} className="shrink-0 opacity-0 group-hover:opacity-40 transition-opacity" />
      </button>
    </td>
  );
}
