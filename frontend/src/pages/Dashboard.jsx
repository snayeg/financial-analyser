import { useState, useEffect } from "react";
import { FileDown, ChevronLeft, ChevronRight } from "lucide-react";
import { fmtCurrency } from "../utils/fmt.js";
import SummaryCards    from "../components/dashboard/SummaryCards.jsx";
import Commentary      from "../components/dashboard/Commentary.jsx";
import ExpenseChart    from "../components/dashboard/ExpenseChart.jsx";
import TrendChart      from "../components/dashboard/TrendChart.jsx";
import FixedVsVariable from "../components/dashboard/FixedVsVariable.jsx";
import { getSummary, exportReport, getAccounts, getRecurring } from "../api/client.js";

const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const now = new Date();

export default function Dashboard() {
  const [month, setMonth]       = useState(now.getMonth() + 1);
  const [year, setYear]         = useState(now.getFullYear());
  const [owner, setOwner]       = useState("");
  const [summary, setSummary]     = useState(null);
  const [recurring, setRecurring] = useState(null);
  const [loading, setLoading]     = useState(true);
  const [accounts, setAccounts]   = useState([]);

  useEffect(() => { getAccounts().then(setAccounts); }, []);

  useEffect(() => {
    setLoading(true);
    const params = { month, year };
    if (owner) params.owner = owner;
    Promise.all([getSummary(params), getRecurring(params)])
      .then(([s, r]) => { setSummary(s); setRecurring(r); })
      .finally(() => setLoading(false));
  }, [month, year, owner]);

  const prevMonth = () => {
    if (month === 1) { setMonth(12); setYear(y => y - 1); }
    else { setMonth(m => m - 1); }
  };
  const nextMonth = () => {
    if (month === 12) { setMonth(1); setYear(y => y + 1); }
    else { setMonth(m => m + 1); }
  };

  const handleExport = () => {
    const params = { month, year };
    if (owner) params.owner = owner;
    exportReport(params);
  };

  return (
    <div className="max-w-7xl mx-auto space-y-4 fade-in">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        {/* Month navigator */}
        <div className="flex items-center gap-1">
          <button onClick={prevMonth} className="p-1 rounded hover:bg-bg-hover text-txt-muted hover:text-txt-primary">
            <ChevronLeft size={16} />
          </button>
          <span className="font-mono text-sm font-medium w-28 text-center">
            {MONTHS[month - 1]} {year}
          </span>
          <button onClick={nextMonth} className="p-1 rounded hover:bg-bg-hover text-txt-muted hover:text-txt-primary">
            <ChevronRight size={16} />
          </button>
        </div>

        <div className="flex items-center gap-2">
          {/* Owner filter */}
          <select
            value={owner}
            onChange={e => setOwner(e.target.value)}
            className="bg-bg-card border border-bg-border rounded px-2 py-1 text-xs text-txt-primary focus:outline-none focus:border-neon-green"
          >
            <option value="">All owners</option>
            <option value="me">Me</option>
            <option value="wife">Wife</option>
            <option value="joint">Joint</option>
          </select>

          {/* Export */}
          <button
            onClick={handleExport}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded border border-bg-border text-xs text-txt-secondary hover:text-txt-primary hover:border-txt-muted transition-colors"
          >
            <FileDown size={13} />
            Export PDF
          </button>
        </div>
      </div>

      {/* Summary cards */}
      <SummaryCards summary={summary} recurring={recurring} />

      {/* Charts + Commentary */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2">
          <TrendChart trend={summary?.monthly_trend} />
        </div>
        <div>
          <Commentary month={month} year={year} owner={owner} />
        </div>
      </div>

      {/* Expense breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <ExpenseChart breakdown={summary?.current?.category_breakdown} />
        <FixedVsVariable month={month} year={year} owner={owner} />

        {/* Top categories table */}
        <div className="bg-bg-card border border-bg-border rounded-lg p-4">
          <h3 className="text-xs font-semibold uppercase tracking-widest text-txt-secondary mb-3">
            Top Expenses
          </h3>
          {loading ? (
            <div className="space-y-2">
              {Array(6).fill(0).map((_, i) => (
                <div key={i} className="h-6 bg-bg-hover rounded animate-pulse" />
              ))}
            </div>
          ) : summary?.current?.category_breakdown?.length === 0 ? (
            <p className="text-xs text-txt-muted">No data</p>
          ) : (
            <div className="space-y-1">
              {(summary?.current?.category_breakdown || []).slice(0, 8).map((cat, i) => (
                <div key={i} className="flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: cat.color }} />
                  <span className="text-xs text-txt-secondary flex-1 truncate">{cat.category_name}</span>
                  <span className="text-xs font-mono text-neon-red">
                    {fmtCurrency(Math.abs(cat.total))}
                  </span>
                  <span className="text-[10px] text-txt-muted w-10 text-right">{cat.percentage.toFixed(1)}%</span>
                  {/* Mini bar */}
                  <div className="w-16 h-1 bg-bg-hover rounded-full overflow-hidden">
                    <div className="h-full rounded-full" style={{ width: `${cat.percentage}%`, backgroundColor: cat.color }} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
