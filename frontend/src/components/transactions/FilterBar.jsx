import { SlidersHorizontal, AlertTriangle, Search } from "lucide-react";

const MONTHS = [
  "January","February","March","April","May","June",
  "July","August","September","October","November","December",
];

export default function FilterBar({ filters, setFilters, accounts, categories, search, setSearch }) {
  const set = (key, val) => setFilters(f => ({ ...f, [key]: val }));

  return (
    <div className="flex flex-wrap items-center gap-2 bg-bg-panel border border-bg-border rounded-lg px-3 py-2">
      <SlidersHorizontal size={13} className="text-txt-muted shrink-0" />

      {/* Month */}
      <select
        value={filters.month}
        onChange={e => set("month", Number(e.target.value))}
        className="bg-bg-card border border-bg-border rounded px-2 py-1 text-xs text-txt-primary focus:outline-none focus:border-neon-green"
      >
        {MONTHS.map((m, i) => <option key={i} value={i+1}>{m}</option>)}
      </select>

      {/* Year */}
      <input
        type="number"
        value={filters.year}
        onChange={e => set("year", Number(e.target.value))}
        className="w-20 bg-bg-card border border-bg-border rounded px-2 py-1 text-xs text-txt-primary focus:outline-none focus:border-neon-green"
      />

      <span className="text-bg-border">|</span>

      {/* Owner */}
      <select
        value={filters.owner}
        onChange={e => set("owner", e.target.value)}
        className="bg-bg-card border border-bg-border rounded px-2 py-1 text-xs text-txt-primary focus:outline-none focus:border-neon-green"
      >
        <option value="">All owners</option>
        <option value="me">Me</option>
        <option value="wife">Wife</option>
        <option value="joint">Joint</option>
      </select>

      {/* Account type */}
      <select
        value={filters.account_type}
        onChange={e => set("account_type", e.target.value)}
        className="bg-bg-card border border-bg-border rounded px-2 py-1 text-xs text-txt-primary focus:outline-none focus:border-neon-green"
      >
        <option value="">All types</option>
        <option value="checking">Checking</option>
        <option value="savings">Savings</option>
        <option value="home_loan">Home Loan</option>
        <option value="car_loan">Car Loan</option>
      </select>

      {/* Account */}
      <select
        value={filters.account_id}
        onChange={e => set("account_id", e.target.value)}
        className="bg-bg-card border border-bg-border rounded px-2 py-1 text-xs text-txt-primary focus:outline-none focus:border-neon-green"
      >
        <option value="">All accounts</option>
        {accounts.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
      </select>

      {/* Category */}
      <select
        value={filters.category_id}
        onChange={e => set("category_id", e.target.value)}
        className="bg-bg-card border border-bg-border rounded px-2 py-1 text-xs text-txt-primary focus:outline-none focus:border-neon-green"
      >
        <option value="">All categories</option>
        {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
      </select>

      <span className="text-bg-border">|</span>

      {/* Flagged toggle */}
      <button
        onClick={() => set("flagged_only", !filters.flagged_only)}
        className={`flex items-center gap-1 text-xs px-2 py-1 rounded transition-colors
          ${filters.flagged_only ? "bg-neon-yellow/20 text-neon-yellow border border-neon-yellow/40" : "text-txt-muted hover:text-txt-primary border border-transparent"}`}
      >
        <AlertTriangle size={11} />
        Flagged only
      </button>

      <span className="text-bg-border">|</span>

      {/* Description search */}
      <div className="relative">
        <Search size={11} className="absolute left-2 top-1/2 -translate-y-1/2 text-txt-muted pointer-events-none" />
        <input
          type="text"
          placeholder="Search descriptions…"
          value={search}
          onChange={e => setSearch(e.target.value)}
          className="pl-6 pr-2 py-1 bg-bg-card border border-bg-border rounded text-xs text-txt-primary placeholder:text-txt-muted focus:outline-none focus:border-neon-green w-44"
        />
      </div>
    </div>
  );
}
