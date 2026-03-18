import { useEffect, useState } from "react";
import { Plus, Trash2, Building2 } from "lucide-react";
import { getAccounts, createAccount, deleteAccount } from "../api/client.js";

const TYPES  = ["checking","savings","home_loan","car_loan"];
const OWNERS = ["me","wife","joint"];

const EMPTY = { name: "", account_type: "checking", owner: "me", bank_name: "", account_number_last4: "" };

export default function Accounts() {
  const [accounts, setAccounts] = useState([]);
  const [form, setForm]         = useState(EMPTY);
  const [saving, setSaving]     = useState(false);

  const load = () => getAccounts().then(setAccounts);
  useEffect(() => { load(); }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await createAccount(form);
      setForm(EMPTY);
      load();
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm("Deactivate this account?")) return;
    await deleteAccount(id);
    load();
  };

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));

  return (
    <div className="max-w-3xl mx-auto space-y-6 fade-in">
      <h1 className="text-sm font-semibold text-txt-primary">Accounts</h1>

      {/* Add form */}
      <form onSubmit={handleCreate} className="bg-bg-card border border-bg-border rounded-lg p-4 space-y-3">
        <h2 className="text-xs font-semibold text-txt-secondary uppercase tracking-widest">Add Account</h2>
        <div className="grid grid-cols-2 gap-3">
          <div className="col-span-2">
            <label className="block text-xs text-txt-muted mb-1">Account Name *</label>
            <input required value={form.name} onChange={e => set("name", e.target.value)} placeholder="e.g. Chase Checking"
              className="w-full bg-bg-base border border-bg-border rounded px-3 py-2 text-xs text-txt-primary focus:outline-none focus:border-neon-green" />
          </div>
          <div>
            <label className="block text-xs text-txt-muted mb-1">Type</label>
            <select value={form.account_type} onChange={e => set("account_type", e.target.value)}
              className="w-full bg-bg-base border border-bg-border rounded px-3 py-2 text-xs text-txt-primary focus:outline-none focus:border-neon-green">
              {TYPES.map(t => <option key={t} value={t}>{t.replace("_"," ")}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs text-txt-muted mb-1">Owner</label>
            <select value={form.owner} onChange={e => set("owner", e.target.value)}
              className="w-full bg-bg-base border border-bg-border rounded px-3 py-2 text-xs text-txt-primary focus:outline-none focus:border-neon-green">
              {OWNERS.map(o => <option key={o} value={o}>{o.charAt(0).toUpperCase() + o.slice(1)}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs text-txt-muted mb-1">Bank Name</label>
            <input value={form.bank_name} onChange={e => set("bank_name", e.target.value)} placeholder="e.g. Chase Bank"
              className="w-full bg-bg-base border border-bg-border rounded px-3 py-2 text-xs text-txt-primary focus:outline-none focus:border-neon-green" />
          </div>
          <div>
            <label className="block text-xs text-txt-muted mb-1">Last 4 Digits</label>
            <input value={form.account_number_last4} onChange={e => set("account_number_last4", e.target.value)} maxLength={4} placeholder="1234"
              className="w-full bg-bg-base border border-bg-border rounded px-3 py-2 text-xs text-txt-primary focus:outline-none focus:border-neon-green" />
          </div>
        </div>
        <button type="submit" disabled={saving}
          className="flex items-center gap-1.5 px-4 py-2 rounded bg-neon-green text-bg-base text-xs font-bold hover:opacity-90 transition-opacity disabled:opacity-50">
          <Plus size={13} /> Add Account
        </button>
      </form>

      {/* Account list */}
      <div className="bg-bg-card border border-bg-border rounded-lg overflow-hidden">
        {accounts.length === 0 ? (
          <p className="text-xs text-txt-muted p-6 text-center">No accounts yet. Add one above.</p>
        ) : (
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-bg-border bg-bg-panel">
                {["Name","Type","Owner","Bank","Last 4",""].map(h => (
                  <th key={h} className="px-4 py-2.5 text-left text-[10px] text-txt-muted uppercase tracking-widest font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {accounts.map(a => (
                <tr key={a.id} className="border-b border-bg-border last:border-0 hover:bg-bg-hover">
                  <td className="px-4 py-2.5 flex items-center gap-1.5">
                    <Building2 size={12} className="text-txt-muted" />
                    <span className="text-txt-primary">{a.name}</span>
                  </td>
                  <td className="px-4 py-2.5 text-txt-secondary">{a.account_type.replace("_"," ")}</td>
                  <td className="px-4 py-2.5 text-txt-secondary capitalize">{a.owner}</td>
                  <td className="px-4 py-2.5 text-txt-muted">{a.bank_name || "—"}</td>
                  <td className="px-4 py-2.5 font-mono text-txt-muted">···{a.account_number_last4 || "—"}</td>
                  <td className="px-4 py-2.5">
                    <button onClick={() => handleDelete(a.id)} className="text-txt-muted hover:text-neon-red transition-colors">
                      <Trash2 size={12} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
