import { useEffect, useState } from "react";
import { Save, Info } from "lucide-react";
import { getSettings, updateSetting } from "../api/client.js";

export default function Settings() {
  const [settings, setSettings] = useState([]);
  const [vals, setVals]         = useState({});
  const [saved, setSaved]       = useState({});
  const [loading, setLoading]   = useState(true);

  useEffect(() => {
    getSettings().then(data => {
      setSettings(data);
      const map = {};
      data.forEach(s => { map[s.key] = s.value ?? ""; });
      setVals(map);
    }).finally(() => setLoading(false));
  }, []);

  const handleSave = async (key) => {
    await updateSetting(key, vals[key]);
    setSaved(s => ({ ...s, [key]: true }));
    setTimeout(() => setSaved(s => ({ ...s, [key]: false })), 1800);
  };

  if (loading) return <p className="text-xs text-txt-muted p-6">Loading settings…</p>;

  return (
    <div className="max-w-2xl mx-auto space-y-6 fade-in">
      <div>
        <h1 className="text-sm font-semibold text-txt-primary">Settings & Benchmarks</h1>
        <p className="text-xs text-txt-muted">Configure your targets and display preferences.</p>
      </div>

      <div className="bg-bg-card border border-bg-border rounded-lg divide-y divide-bg-border">
        {settings.map(s => (
          <div key={s.key} className="px-5 py-4 flex items-center gap-4">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="text-xs font-medium text-txt-primary">
                  {s.key.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase())}
                </span>
              </div>
              {s.description && (
                <p className="text-[10px] text-txt-muted mt-0.5 flex items-center gap-1">
                  <Info size={9} /> {s.description}
                </p>
              )}
            </div>
            <div className="flex items-center gap-2">
              <input
                value={vals[s.key] ?? ""}
                onChange={e => setVals(v => ({ ...v, [s.key]: e.target.value }))}
                className="w-32 bg-bg-base border border-bg-border rounded px-2 py-1 text-xs font-mono text-txt-primary focus:outline-none focus:border-neon-green"
              />
              <button
                onClick={() => handleSave(s.key)}
                className={`flex items-center gap-1 px-2.5 py-1 rounded text-xs font-medium transition-colors
                  ${saved[s.key]
                    ? "bg-neon-green/20 text-neon-green"
                    : "bg-bg-hover border border-bg-border text-txt-secondary hover:text-txt-primary"}`}
              >
                <Save size={11} />
                {saved[s.key] ? "Saved!" : "Save"}
              </button>
            </div>
          </div>
        ))}
      </div>

      <div className="bg-bg-card border border-bg-border rounded-lg p-5">
        <h2 className="text-xs font-semibold text-txt-secondary uppercase tracking-widest mb-3">Benchmark Reference</h2>
        <div className="space-y-2 text-xs text-txt-muted">
          <p><span className="text-neon-green">■</span> <strong className="text-txt-secondary">Excellent savings rate:</strong> &gt; 20% of gross income</p>
          <p><span className="text-neon-yellow">■</span> <strong className="text-txt-secondary">Adequate savings rate:</strong> 10–20%</p>
          <p><span className="text-neon-red">■</span> <strong className="text-txt-secondary">Below benchmark:</strong> &lt; 10%</p>
          <p className="pt-2 border-t border-bg-border">The 50/30/20 rule: 50% needs, 30% wants, 20% savings & debt repayment.</p>
        </div>
      </div>
    </div>
  );
}
