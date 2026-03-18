import { useState, useEffect, useMemo } from "react";
import { AlertTriangle, CheckCircle, Loader, ChevronUp, ChevronDown, ChevronsUpDown, Repeat } from "lucide-react";
import { getTransactions, getCategories } from "../../api/client.js";
import { fmtCurrency } from "../../utils/fmt.js";
import CategoryCell from "./CategoryCell.jsx";
import FilterBar from "./FilterBar.jsx";

const now = new Date();

const DEFAULT_FILTERS = {
  month:        now.getMonth() + 1,
  year:         now.getFullYear(),
  owner:        "",
  account_type: "",
  account_id:   "",
  category_id:  "",
  flagged_only: false,
};

function AmountCell({ amount }) {
  const pos = amount >= 0;
  return (
    <td className={`px-3 py-2 text-right font-mono text-xs ${pos ? "text-neon-green" : "text-neon-red"}`}>
      {pos ? "+" : "−"}{fmtCurrency(Math.abs(amount))}
    </td>
  );
}

export default function TransactionTable({ accounts }) {
  const [filters, setFilters]       = useState(DEFAULT_FILTERS);
  const [txns, setTxns]             = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading]       = useState(false);
  const [search, setSearch]         = useState("");
  const [sortDir, setSortDir]       = useState(null); // null | 'asc' | 'desc'

  useEffect(() => {
    getCategories().then(setCategories);
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = {
      month:        filters.month,
      year:         filters.year,
      flagged_only: filters.flagged_only,
    };
    if (filters.owner)        params.owner        = filters.owner;
    if (filters.account_type) params.account_type = filters.account_type;
    if (filters.account_id)   params.account_id   = filters.account_id;
    if (filters.category_id)  params.category_id  = filters.category_id;

    getTransactions(params).then(setTxns).finally(() => setLoading(false));
  }, [filters]);

  const handleUpdated = (updated) => {
    setTxns(prev => prev.map(t => t.id === updated.id ? updated : t));
  };

  // Client-side: apply description search + amount sort
  const displayed = useMemo(() => {
    let list = txns;
    if (search.trim()) {
      const q = search.toLowerCase();
      list = list.filter(t => t.description.toLowerCase().includes(q));
    }
    if (sortDir) {
      list = [...list].sort((a, b) =>
        sortDir === "asc" ? a.amount - b.amount : b.amount - a.amount
      );
    }
    return list;
  }, [txns, search, sortDir]);

  const cycleSort = () =>
    setSortDir(d => d === null ? "desc" : d === "desc" ? "asc" : null);

  const flaggedCount = displayed.filter(t => t.is_flagged).length;
  const net = displayed.reduce((s, t) => s + t.amount, 0);

  return (
    <div className="space-y-3">
      <FilterBar
        filters={filters}
        setFilters={setFilters}
        accounts={accounts}
        categories={categories}
        search={search}
        setSearch={setSearch}
      />

      {/* Stats row */}
      <div className="flex items-center justify-between text-xs text-txt-muted px-1">
        <div className="flex items-center gap-3">
          <span>{displayed.length} transactions</span>
          {filters.category_id && (
            <span className={`font-mono font-medium ${net >= 0 ? "text-neon-green" : "text-neon-red"}`}>
              Net: {net >= 0 ? "+" : "−"}{fmtCurrency(Math.abs(net))}
            </span>
          )}
        </div>
        {flaggedCount > 0 && (
          <span className="flex items-center gap-1 text-neon-yellow">
            <AlertTriangle size={11} /> {flaggedCount} need review
          </span>
        )}
      </div>

      {/* Table */}
      <div className="bg-bg-card border border-bg-border rounded-lg overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-16 gap-2 text-txt-muted text-xs">
            <Loader size={16} className="animate-spin" /> Loading…
          </div>
        ) : txns.length === 0 ? (
          <div className="flex items-center justify-center py-16 text-xs text-txt-muted">
            No transactions for this period.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="border-b border-bg-border bg-bg-panel">
                  {["Date","Account","Description","Category"].map(h => (
                    <th key={h} className="px-3 py-2.5 text-left text-[10px] text-txt-muted uppercase tracking-widest font-medium whitespace-nowrap">
                      {h}
                    </th>
                  ))}
                  <th
                    onClick={cycleSort}
                    className="px-3 py-2.5 text-right text-[10px] text-txt-muted uppercase tracking-widest font-medium whitespace-nowrap cursor-pointer hover:text-txt-primary select-none"
                  >
                    <span className="inline-flex items-center gap-1 justify-end">
                      Amount
                      {sortDir === "desc" ? <ChevronDown size={11} /> : sortDir === "asc" ? <ChevronUp size={11} /> : <ChevronsUpDown size={11} className="opacity-40" />}
                    </span>
                  </th>
                  <th className="px-3 py-2.5 text-left text-[10px] text-txt-muted uppercase tracking-widest font-medium whitespace-nowrap">
                    Status
                  </th>
                </tr>
              </thead>
              <tbody>
                {displayed.map((txn) => (
                  <tr key={txn.id} className="txn-row border-b border-bg-border last:border-0">
                    <td className="px-3 py-2 font-mono text-txt-muted whitespace-nowrap">
                      {txn.date}
                    </td>
                    <td className="px-3 py-2 text-txt-muted whitespace-nowrap max-w-[120px] truncate">
                      {txn.account?.name || "—"}
                    </td>
                    <td className="px-3 py-2 text-txt-secondary max-w-[220px] truncate" title={txn.description}>
                      {txn.description}
                    </td>

                    {/* Clickable category cell */}
                    <CategoryCell
                      txn={txn}
                      categories={categories}
                      onUpdated={handleUpdated}
                    />

                    <AmountCell amount={txn.amount} />

                    <td className="px-3 py-2">
                      <div className="flex items-center gap-1.5">
                        {txn.manual_override ? (
                          <span className="flex items-center gap-1 text-neon-green/70 text-[10px]">
                            <CheckCircle size={10} /> Reviewed
                          </span>
                        ) : txn.is_flagged ? (
                          <span className="flex items-center gap-1 text-neon-yellow text-[10px]">
                            <AlertTriangle size={10} /> Review
                          </span>
                        ) : (
                          <span className="text-txt-muted text-[10px]">
                            {(txn.confidence_score * 100).toFixed(0)}%
                          </span>
                        )}
                        {txn.is_recurring && (
                          <span
                            title={txn.recurrence_type === "fixed" ? "Fixed recurring" : "Variable recurring"}
                            className={`flex items-center gap-0.5 text-[10px] ${txn.recurrence_type === "fixed" ? "text-neon-red/70" : "text-neon-yellow/70"}`}
                          >
                            <Repeat size={9} />
                            {txn.recurrence_type === "fixed" ? "F" : "V"}
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
