import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { fmtCurrency, fmtCompact } from "../../utils/fmt.js";

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-bg-panel border border-bg-border rounded px-3 py-2 text-xs shadow-lg">
      <p className="text-txt-secondary mb-1">{label}</p>
      {payload.map((p, i) => (
        <div key={i} className="flex items-center gap-2">
          <span style={{ color: p.color }}>■</span>
          <span className="text-txt-secondary">{p.name}:</span>
          <span className="font-mono" style={{ color: p.color }}>
            {fmtCurrency(Math.abs(p.value), 0)}
          </span>
        </div>
      ))}
    </div>
  );
};

export default function TrendChart({ trend }) {
  if (!trend || trend.length === 0) {
    return (
      <div className="bg-bg-card border border-bg-border rounded-lg p-4 h-56 flex items-center justify-center">
        <p className="text-xs text-txt-muted">No trend data</p>
      </div>
    );
  }

  const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  const data = trend.map(t => ({
    label: `${MONTHS[t.month - 1]} ${t.year}`,
    Income:   t.total_income,
    Expenses: Math.abs(t.total_expenses),
    Savings:  t.net_savings,
  }));

  return (
    <div className="bg-bg-card border border-bg-border rounded-lg p-4">
      <h3 className="text-xs font-semibold uppercase tracking-widest text-txt-secondary mb-3">
        6-Month Trend
      </h3>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 0 }} barCategoryGap="30%">
          <CartesianGrid stroke="#1e1e1e" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="label" tick={{ fill: "#8a8a8a", fontSize: 10 }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fill: "#8a8a8a", fontSize: 10 }} tickFormatter={fmtCompact} axisLine={false} tickLine={false} width={52} />
          <Tooltip content={<CustomTooltip />} />
          <Bar dataKey="Income"   fill="#00ff88" opacity={0.85} radius={[2, 2, 0, 0]} />
          <Bar dataKey="Expenses" fill="#ff3355" opacity={0.85} radius={[2, 2, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
