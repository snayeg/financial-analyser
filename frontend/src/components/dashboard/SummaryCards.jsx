import { TrendingUp, TrendingDown, Minus } from "lucide-react";
import { fmtCurrency } from "../../utils/fmt.js";

function MomBadge({ pct }) {
  if (pct == null) return null;
  const up = pct > 0;
  const Icon = Math.abs(pct) < 0.5 ? Minus : up ? TrendingUp : TrendingDown;
  return (
    <span className={`inline-flex items-center gap-0.5 text-xs font-mono ${up ? "text-neon-green" : "text-neon-red"}`}>
      <Icon size={11} />
      {up ? "+" : ""}{pct.toFixed(1)}%
    </span>
  );
}

function Card({ label, value, valueClass, sub, pct, glow }) {
  return (
    <div className={`bg-bg-card border border-bg-border rounded-lg p-4 flex flex-col gap-1 ${glow}`}>
      <span className="text-xs text-txt-muted uppercase tracking-widest">{label}</span>
      <span className={`text-2xl font-mono font-bold ${valueClass}`}>{value}</span>
      <div className="flex items-center justify-between mt-1">
        <span className="text-xs text-txt-muted">{sub}</span>
        <MomBadge pct={pct} />
      </div>
    </div>
  );
}

export default function SummaryCards({ summary, recurring }) {
  if (!summary) {
    return (
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {["Income","Expenses","Net Savings","Fixed vs Variable"].map(l => (
          <div key={l} className="bg-bg-card border border-bg-border rounded-lg p-4 h-24 animate-pulse" />
        ))}
      </div>
    );
  }

  const { current, mom_income_pct, mom_expense_pct, mom_savings_pct } = summary;

  const fixedTotal    = recurring?.fixed_total ?? 0;
  const variableTotal = recurring?.variable_total ?? 0;
  const recurringTotal = fixedTotal + variableTotal;
  const fixedPct = recurringTotal > 0 ? (fixedTotal / recurringTotal) * 100 : null;

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      <Card
        label="Total Income"
        value={fmtCurrency(current.total_income)}
        valueClass="text-neon-green"
        sub={`${current.transaction_count} txns`}
        pct={mom_income_pct}
        glow="card-glow-green"
      />
      <Card
        label="Total Expenses"
        value={fmtCurrency(Math.abs(current.total_expenses))}
        valueClass="text-neon-red"
        sub="outflows"
        pct={mom_expense_pct ? -mom_expense_pct : null}
        glow="card-glow-red"
      />
      <Card
        label="Net Savings"
        value={fmtCurrency(current.net_savings)}
        valueClass={current.net_savings >= 0 ? "text-neon-green" : "text-neon-red"}
        sub="income − expenses"
        pct={mom_savings_pct}
        glow={current.net_savings >= 0 ? "card-glow-green" : "card-glow-red"}
      />
      <Card
        label="Fixed vs Variable"
        value={fixedPct != null ? `${fixedPct.toFixed(0)}% fixed` : "—"}
        valueClass={fixedPct == null ? "text-txt-muted" : fixedPct >= 70 ? "text-neon-red" : "text-neon-yellow"}
        sub={recurringTotal > 0 ? `${fmtCurrency(fixedTotal, 0)} / ${fmtCurrency(variableTotal, 0)}` : "no recurring data"}
        glow=""
      />
    </div>
  );
}
