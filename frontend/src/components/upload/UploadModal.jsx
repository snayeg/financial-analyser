import { useState, useEffect, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, X, CheckCircle, AlertCircle, Loader } from "lucide-react";
import { getAccounts, uploadStatement } from "../../api/client.js";

const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

function fmtDate(d) {
  if (!d) return "?";
  const dt = new Date(d);
  return `${dt.getUTCDate()} ${MONTHS[dt.getUTCMonth()]} ${dt.getUTCFullYear()}`;
}

export default function UploadModal({ onClose }) {
  const [accounts, setAccounts]       = useState([]);
  const [accountId, setAccountId]     = useState("");
  const [files, setFiles]             = useState([]);
  const [status, setStatus]           = useState("idle"); // idle | uploading | done | error
  const [results, setResults]         = useState([]);

  useEffect(() => {
    getAccounts().then(setAccounts);
  }, []);

  const onDrop = useCallback((accepted) => {
    setFiles(prev => [...prev, ...accepted.filter(f => f.type === "application/pdf" || f.name.endsWith(".pdf"))]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop, accept: { "application/pdf": [".pdf"] }, multiple: true });

  const handleUpload = async () => {
    if (!accountId || files.length === 0) return;
    setStatus("uploading");
    const res = [];
    for (const f of files) {
      try {
        const stmt = await uploadStatement(f, Number(accountId));
        res.push({
          name: f.name,
          ok: true,
          count: stmt.transaction_count,
          skipped: stmt.skipped_count,
          date_from: stmt.date_from,
          date_to: stmt.date_to,
          status: stmt.status,
        });
      } catch (e) {
        res.push({ name: f.name, ok: false, error: e.message });
      }
    }
    setResults(res);
    setStatus("done");
    // Reload the page after upload so dashboard refreshes
    setTimeout(() => { window.location.reload(); }, 1800);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75" onClick={e => e.target === e.currentTarget && onClose()}>
      <div className="bg-bg-panel border border-bg-border rounded-lg w-full max-w-lg mx-4 fade-in">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-bg-border">
          <h2 className="font-semibold text-sm text-txt-primary">Upload Bank Statements</h2>
          <button onClick={onClose} className="text-txt-muted hover:text-txt-primary"><X size={16} /></button>
        </div>

        <div className="p-5 space-y-4">
          {status === "idle" && (
            <>
              {/* Dropzone */}
              <div
                {...getRootProps()}
                className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors
                  ${isDragActive ? "border-neon-green bg-neon-green/5" : "border-bg-border hover:border-txt-muted"}`}
              >
                <input {...getInputProps()} />
                <Upload size={28} className="mx-auto mb-2 text-txt-muted" />
                <p className="text-sm text-txt-secondary">Drag & drop PDF statements here, or click to browse</p>
                <p className="text-xs text-txt-muted mt-1">Multiple files supported</p>
              </div>

              {/* Selected files */}
              {files.length > 0 && (
                <div className="space-y-1 max-h-28 overflow-auto">
                  {files.map((f, i) => (
                    <div key={i} className="flex items-center justify-between text-xs text-txt-secondary bg-bg-card px-3 py-1.5 rounded">
                      <span className="truncate">{f.name}</span>
                      <button onClick={() => setFiles(prev => prev.filter((_, j) => j !== i))} className="ml-2 text-txt-muted hover:text-neon-red">
                        <X size={12} />
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {/* Account selection */}
              <div>
                <label className="block text-xs text-txt-muted mb-1">Account *</label>
                <select
                  value={accountId}
                  onChange={e => setAccountId(e.target.value)}
                  className="w-full bg-bg-card border border-bg-border rounded px-3 py-2 text-xs text-txt-primary focus:outline-none focus:border-neon-green"
                >
                  <option value="">Select account…</option>
                  {accounts.map(a => (
                    <option key={a.id} value={a.id}>{a.name} ({a.bank_name})</option>
                  ))}
                </select>
              </div>

              <button
                onClick={handleUpload}
                disabled={!accountId || files.length === 0}
                className="w-full py-2.5 rounded bg-neon-green text-bg-base text-sm font-bold hover:opacity-90 transition-opacity disabled:opacity-30 disabled:cursor-not-allowed"
              >
                Upload {files.length > 0 ? `${files.length} File(s)` : ""}
              </button>

              {accounts.length === 0 && (
                <p className="text-xs text-neon-yellow text-center">
                  ⚠ No accounts found. Please <a href="/accounts" className="underline">add an account</a> first.
                </p>
              )}
            </>
          )}

          {status === "uploading" && (
            <div className="flex flex-col items-center gap-3 py-8">
              <Loader size={28} className="animate-spin text-neon-green" />
              <p className="text-sm text-txt-secondary">Parsing PDF statements…</p>
            </div>
          )}

          {status === "done" && (
            <div className="space-y-2">
              {results.map((r, i) => (
                <div key={i} className={`flex items-center gap-2 text-xs px-3 py-2 rounded
                  ${r.ok ? "bg-neon-green/10 text-neon-green" : "bg-neon-red/10 text-neon-red"}`}>
                  {r.ok ? (
                    <>
                      <CheckCircle size={14} />
                      <span>
                        <span className="font-semibold">{r.name}</span>
                        {" — "}
                        {r.date_from && r.date_to
                          ? `${fmtDate(r.date_from)} – ${fmtDate(r.date_to)} · `
                          : ""}
                        {r.count} new
                        {r.skipped > 0 && `, ${r.skipped} skipped`}
                      </span>
                    </>
                  ) : (
                    <><AlertCircle size={14} /> {r.name} — {r.error}</>
                  )}
                </div>
              ))}
              <p className="text-xs text-txt-muted text-center pt-2">Refreshing dashboard…</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
