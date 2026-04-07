import React, { useState, useMemo } from "react";
import { useExpenses } from "../context/ExpenseContext";
import Input from "../components/Input";
import Button from "../components/Button";

const CATEGORY_COLORS = {
  "Food & Dining": { bg: "bg-amber-500/10", text: "text-amber-400" },
  Electronics: { bg: "bg-blue-500/10", text: "text-blue-400" },
  Transport: { bg: "bg-violet-500/10", text: "text-violet-400" },
  Accommodation: { bg: "bg-pink-500/10", text: "text-pink-400" },
  Subscriptions: { bg: "bg-teal-500/10", text: "text-teal-400" },
  Healthcare: { bg: "bg-red-500/10", text: "text-red-400" },
  Shopping: { bg: "bg-orange-500/10", text: "text-orange-400" },
};

const CATEGORIES = ["All", "Food & Dining", "Electronics", "Transport", "Accommodation", "Subscriptions", "Healthcare", "Shopping"];

const ExpensePage = () => {
  const { expenses, loading } = useExpenses();
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [sortBy, setSortBy] = useState("date");
  const [sortDir, setSortDir] = useState("desc");
  const [page, setPage] = useState(1);
  const PAGE_SIZE = 8;

  const filtered = useMemo(() => {
    let result = [...expenses];
    if (search) {
      const q = search.toLowerCase();
      result = result.filter(
        (e) => e.vendor.toLowerCase().includes(q) || e.category.toLowerCase().includes(q)
      );
    }
    if (categoryFilter !== "All") result = result.filter((e) => e.category === categoryFilter);
    if (statusFilter !== "All") result = result.filter((e) => e.status === statusFilter);
    result.sort((a, b) => {
      let va = a[sortBy], vb = b[sortBy];
      if (sortBy === "amount") { va = +va; vb = +vb; }
      if (va < vb) return sortDir === "asc" ? -1 : 1;
      if (va > vb) return sortDir === "asc" ? 1 : -1;
      return 0;
    });
    return result;
  }, [expenses, search, categoryFilter, statusFilter, sortBy, sortDir]);

  const paginated = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const totalPages = Math.ceil(filtered.length / PAGE_SIZE);

  const handleSort = (col) => {
    if (sortBy === col) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else { setSortBy(col); setSortDir("desc"); }
  };

  const SortIcon = ({ col }) => {
    if (sortBy !== col) return <span className="opacity-20 ml-1">↕</span>;
    return <span className="text-netflix-red ml-1">{sortDir === "asc" ? "↑" : "↓"}</span>;
  };

  const totalFiltered = filtered.reduce((s, e) => s + e.amount, 0);

  return (
    <div className="p-6 md:p-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-8 animate-fade-up">
        <h1 className="font-display text-3xl font-bold text-white mb-1">Expenses</h1>
        <p className="text-slate-muted text-sm">
          {filtered.length} records · Total{" "}
          <span className="text-netflix-red font-mono">
            ₹{totalFiltered.toFixed(2)}
          </span>
        </p>
      </div>

      {/* Filters */}
      <div
        className="flex flex-col md:flex-row gap-3 mb-6 animate-fade-up"
        style={{ animationDelay: "100ms", animationFillMode: "both" }}
      >
        <div className="flex-1">
          <Input
            placeholder="Search vendor or category…"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            icon={
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="11" cy="11" r="8" />
                <line x1="21" y1="21" x2="16.65" y2="16.65" />
              </svg>
            }
          />
        </div>
        <select
          value={categoryFilter}
          onChange={(e) => { setCategoryFilter(e.target.value); setPage(1); }}
          className="bg-[#111118] text-[#e8e8f0] border border-[rgba(255,255,255,0.06)] rounded-2xl px-4 py-3.5 text-sm focus:outline-none focus:border-[rgba(200,241,53,0.4)] cursor-pointer"
        >
          {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
          className="bg-[#111118] text-[#e8e8f0] border border-[rgba(255,255,255,0.06)] rounded-2xl px-4 py-3.5 text-sm focus:outline-none focus:border-[rgba(200,241,53,0.4)] cursor-pointer"
        >
          <option>All</option>
          <option value="verified">Verified</option>
          <option value="pending">Pending</option>
        </select>
        {(search || categoryFilter !== "All" || statusFilter !== "All") && (
          <Button
            variant="ghost"
            size="md"
            onClick={() => { setSearch(""); setCategoryFilter("All"); setStatusFilter("All"); setPage(1); }}
          >
            Clear
          </Button>
        )}
      </div>

      {/* Table */}
      <div
        className="bg-[#111118] rounded-2xl border border-[rgba(255,255,255,0.06)] overflow-hidden animate-fade-up"
        style={{ animationDelay: "200ms", animationFillMode: "both" }}
      >
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-[rgba(255,255,255,0.05)]">
                {[
                  { key: "date", label: "Date" },
                  { key: "vendor", label: "Vendor" },
                  { key: "category", label: "Category" },
                  { key: "amount", label: "Amount" },
                  { key: "status", label: "Status" },
                ].map((col) => (
                  <th
                    key={col.key}
                    onClick={() => handleSort(col.key)}
                    className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-widest text-slate-muted font-display cursor-pointer hover:text-slate-light select-none transition-colors"
                  >
                    {col.label}
                    <SortIcon col={col.key} />
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[rgba(255,255,255,0.03)]">
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-6 py-16 text-center text-[#555566]">
                    <div className="flex items-center justify-center gap-3">
                      <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <circle className="opacity-25" cx="12" cy="12" r="10" />
                        <path className="opacity-75" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" fill="currentColor" />
                      </svg>
                      Loading expenses...
                    </div>
                  </td>
                </tr>
              ) : paginated.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-6 py-16 text-center text-[#555566]">
                    <svg className="w-12 h-12 mx-auto mb-3 opacity-30" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                      <circle cx="11" cy="11" r="8" />
                      <line x1="21" y1="21" x2="16.65" y2="16.65" />
                    </svg>
                    No expenses match your filters
                  </td>
                </tr>
              ) : (
                paginated.map((expense, i) => {
                  const catStyle = CATEGORY_COLORS[expense.category] || { bg: "bg-[#8888AA]/10", text: "text-[#8888AA]" };
                  return (
                    <tr key={expense.id} className="hover:bg-[rgba(255,255,255,0.03)] transition-colors group">
                      <td className="px-6 py-4 text-sm text-slate-muted font-mono whitespace-nowrap">
                        {expense.date}
                      </td>
                      <td className="px-6 py-4">
                        <span className="text-sm font-medium text-white">{expense.vendor}</span>
                      </td>
                      <td className="px-6 py-4">
                        <span className={`inline-flex items-center px-2.5 py-1 rounded-lg text-xs font-medium ${catStyle.bg} ${catStyle.text}`}>
                          {expense.category}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm font-semibold text-white font-mono whitespace-nowrap">
                        ₹{expense.amount.toFixed(2)}
                      </td>
                      <td className="px-6 py-4">
                        <span
                          className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium ${
                            expense.status === "verified"
                              ? "bg-emerald-500/10 text-emerald-400"
                              : "bg-amber-500/10 text-amber-400"
                          }`}
                        >
                          <span className={`w-1.5 h-1.5 rounded-full ${expense.status === "verified" ? "bg-emerald-400" : "bg-amber-400"}`} />
                          {expense.status}
                        </span>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-6 py-4 border-t border-[rgba(255,255,255,0.1)]">
            <p className="text-xs text-slate-muted">
              Showing {(page - 1) * PAGE_SIZE + 1}–{Math.min(page * PAGE_SIZE, filtered.length)} of {filtered.length}
            </p>
            <div className="flex gap-2">
              <Button
                variant="secondary"
                size="sm"
                disabled={page === 1}
                onClick={() => setPage((p) => p - 1)}
              >
                ← Prev
              </Button>
              <Button
                variant="secondary"
                size="sm"
                disabled={page === totalPages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next →
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default ExpensePage;
