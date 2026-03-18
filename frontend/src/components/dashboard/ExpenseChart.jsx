import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from "recharts";
import { fmtCurrency } from "../../utils/fmt.js";

const CustomTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null;
  const { name, value, payload: p } = payload[0];
  return (
    <div className="bg-bg-panel border border-bg-border rounded px-3 py-2 text-xs shadow-lg">
      <p className="font-semibold text-txt-primary">{name}</p>
      <p className="text-neon-red font-mono">{fmtCurrency(Math.abs(value), 0)}</p>
      <p className="text-txt-muted">{p.percentage?.toFixed(1)}%</p>
    </div>
  );
};

export default function ExpenseChart({ breakdown }) {
  if (!breakdown || breakdown.length === 0) {
    return (
      <div className="bg-bg-card border border-bg-border rounded-lg p-4 h-64 flex items-center justify-center">
        <p className="text-xs text-txt-muted">No expense data</p>
      </div>
    );
  }

  // Take top 10, sum the rest as "Other"
  const sorted = [...breakdown].sort((a, b) => Math.abs(b.total) - Math.abs(a.total));
  const top    = sorted.slice(0, 10);
  const rest   = sorted.slice(10);
  const data   = top.map(d => ({ name: d.category_name, value: Math.abs(d.total), color: d.color, percentage: d.percentage }));
  if (rest.length > 0) {
    const otherTotal = rest.reduce((s, d) => s + Math.abs(d.total), 0);
    const otherPct   = rest.reduce((s, d) => s + (d.percentage || 0), 0);
    data.push({ name: "Other", value: otherTotal, color: "#374151", percentage: otherPct });
  }

  return (
    <div className="bg-bg-card border border-bg-border rounded-lg p-4">
      <h3 className="text-xs font-semibold uppercase tracking-widest text-txt-secondary mb-3">
        Expense Breakdown
      </h3>
      <ResponsiveContainer width="100%" height={220}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            innerRadius={55}
            outerRadius={85}
            paddingAngle={2}
            dataKey="value"
          >
            {data.map((entry, i) => (
              <Cell key={i} fill={entry.color} stroke="transparent" />
            ))}
          </Pie>
          <Tooltip content={<CustomTooltip />} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
