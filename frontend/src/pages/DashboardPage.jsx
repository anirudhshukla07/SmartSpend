import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useExpenses } from "../context/ExpenseContext";
import StatCard from "../components/StatCard";
import Button from "../components/Button";
import DashboardSummary from "../components/DashboardSummary";
import BudgetProgress from "../components/BudgetProgress";
import AnomalyAlerts from "../components/AnomalyAlerts";
import PredictionsCard from "../components/PredictionsCard";
import CoachInsights from "../components/CoachInsights";
import SpendingChart from "../components/SpendingChart";
import Chatbot from "../components/Chatbot";

const CATEGORY_COLORS = {
  "Food & Dining": "#F59E0B",
  Electronics: "#3B82F6",
  Transport: "#8B5CF6",
  Accommodation: "#EC4899",
  Subscriptions: "#14B8A6",
  Healthcare: "#EF4444",
  Shopping: "#F97316",
};

const DashboardPage = () => {
  const { user } = useAuth();
  const { expenses, totalExpenses, monthlyExpenses, loading } = useExpenses();
  const navigate = useNavigate();
  const [isChatbotOpen, setIsChatbotOpen] = useState(false);

  const recentExpenses = expenses.slice(0, 6);
  const categories = [...new Set(expenses.map((e) => e.category))];
  const pendingCount = expenses.filter((e) => e.status === "pending").length;

  const greeting = () => {
    const h = new Date().getHours();
    if (h < 12) return "Good morning";
    if (h < 18) return "Good afternoon";
    return "Good evening";
  };

  return (
    <div className="p-6 md:p-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-start justify-between mb-8 animate-fade-up">
        <div>
          <p className="text-slate-muted text-sm font-mono mb-1">{greeting()},</p>
          <h1 className="font-display text-3xl font-bold text-white capitalize">
            {user?.name || "User"} 👋
          </h1>
        </div>
        <Button
          onClick={() => navigate("/upload")}
          size="md"
          icon={
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="12" y1="5" x2="12" y2="19" />
              <line x1="5" y1="12" x2="19" y2="12" />
            </svg>
          }
        >
          Upload Receipt
        </Button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          label="Total Expenses"
          value={`₹${totalExpenses.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
          sub={`${expenses.length} transactions`}
          accent
          delay={0}
          icon={
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="12" y1="1" x2="12" y2="23" />
              <path d="M17 5H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6" />
            </svg>
          }
        />
        <StatCard
          label="Monthly"
          value={`₹${monthlyExpenses.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
          sub="March 2024"
          delay={100}
          icon={
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <rect x="3" y="4" width="18" height="18" rx="2" />
              <line x1="16" y1="2" x2="16" y2="6" />
              <line x1="8" y1="2" x2="8" y2="6" />
              <line x1="3" y1="10" x2="21" y2="10" />
            </svg>
          }
        />
        <StatCard
          label="Categories"
          value={categories.length}
          sub="Unique categories"
          delay={200}
          icon={
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M4 6h16M4 12h16M4 18h7" />
            </svg>
          }
        />
        <StatCard
          label="Pending"
          value={pendingCount}
          sub="Awaiting review"
          delay={300}
          icon={
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <polyline points="12 6 12 12 16 14" />
            </svg>
          }
        />
      </div>

      {/* AI Financial Coach Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <div className="lg:col-span-2">
          <DashboardSummary />
        </div>
        <div>
          <PredictionsCard />
        </div>
      </div>

      {/* Budget and Anomalies Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <BudgetProgress />
        <AnomalyAlerts />
      </div>

      {/* Coach Insights and Spending Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <div>
          <CoachInsights />
        </div>
        <div className="lg:col-span-2">
          <SpendingChart />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Transactions */}
        <div
          className="lg:col-span-2 bg-[#111118] rounded-2xl border border-[rgba(255,255,255,0.06)] overflow-hidden animate-fade-up"
          style={{ animationDelay: "200ms", animationFillMode: "both" }}
        >
          <div className="flex items-center justify-between px-6 py-5 border-b border-[rgba(255,255,255,0.05)]">
            <h2 className="font-display font-bold text-white text-lg">Recent Transactions</h2>
            <button
              onClick={() => navigate("/expenses")}
              className="text-xs text-netflix-red hover:text-netflix-lightred font-medium transition-colors"
            >
              View all →
            </button>
          </div>
          <div className="divide-y divide-[rgba(255,255,255,0.04)]">
            {loading ? (
              <div className="px-6 py-16 text-center text-[#555566]">
                <div className="flex items-center justify-center gap-3">
                  <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <circle className="opacity-25" cx="12" cy="12" r="10" />
                    <path className="opacity-75" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" fill="currentColor" />
                  </svg>
                  Loading transactions...
                </div>
              </div>
            ) : recentExpenses.length === 0 ? (
              <div className="px-6 py-16 text-center text-[#555566]">
                <svg className="w-12 h-12 mx-auto mb-3 opacity-30" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                </svg>
                <p className="mb-4">No expenses yet</p>
                <Button onClick={() => navigate("/upload")} size="sm">
                  Upload your first receipt
                </Button>
              </div>
            ) : (
              recentExpenses.map((expense, i) => (
                <div
                  key={expense.id}
                  className="flex items-center gap-4 px-6 py-4 hover:bg-[rgba(255,255,255,0.02)] transition-colors"
                  style={{ animationDelay: `${i * 60}ms` }}
                >
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0"
                    style={{ backgroundColor: `${CATEGORY_COLORS[expense.category] || "#8888AA"}20` }}
                  >
                    <span
                      className="text-xs font-bold font-mono"
                      style={{ color: CATEGORY_COLORS[expense.category] || "#8888AA" }}
                    >
                      {expense.category[0]}
                    </span>
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-white truncate">{expense.vendor}</p>
                    <p className="text-xs text-[#555566] mt-0.5">
                      {expense.category} · {expense.date}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-semibold text-white font-mono">
                      ₹{expense.amount.toFixed(2)}
                    </p>
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full ${
                        expense.status === "verified"
                          ? "bg-emerald-500/10 text-emerald-400"
                          : "bg-amber-500/10 text-amber-400"
                      }`}
                    >
                      {expense.status}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Category Breakdown */}
        <div
          className="bg-[#111118] rounded-2xl border border-[rgba(255,255,255,0.06)] overflow-hidden animate-fade-up"
          style={{ animationDelay: "300ms", animationFillMode: "both" }}
        >
          <div className="px-6 py-5 border-b border-[rgba(255,255,255,0.05)]">
            <h2 className="font-display font-bold text-white text-lg">By Category</h2>
          </div>
          <div className="px-6 py-4 space-y-4">
            {loading ? (
              <div className="text-center py-8 text-[#555566]">
                <svg className="animate-spin h-5 w-5 mx-auto" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <circle className="opacity-25" cx="12" cy="12" r="10" />
                  <path className="opacity-75" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" fill="currentColor" />
                </svg>
              </div>
            ) : categories.length === 0 ? (
              <div className="text-center py-8 text-[#555566] text-sm">
                No categories yet
              </div>
            ) : (
              categories.map((cat) => {
                const catTotal = expenses
                  .filter((e) => e.category === cat)
                  .reduce((s, e) => s + e.amount, 0);
                const pct = Math.round((catTotal / totalExpenses) * 100);
                return (
                  <div key={cat}>
                    <div className="flex justify-between items-center mb-1.5">
                      <span className="text-xs text-[#8888AA] font-medium">{cat}</span>
                      <span className="text-xs font-mono text-white">{pct}%</span>
                    </div>
                    <div className="h-1.5 bg-[#1A1A24] rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all duration-700"
                        style={{
                          width: `${pct}%`,
                          backgroundColor: CATEGORY_COLORS[cat] || "#8888AA",
                        }}
                      />
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Quick action */}
          <div className="px-6 pb-6 pt-2">
            <button
              onClick={() => navigate("/upload")}
              className="w-full mt-4 border border-dashed border-netflix-red/30 rounded-xl py-4 text-slate-muted hover:text-netflix-red hover:border-netflix-red/60 hover:bg-netflix-red/5 transition-all text-sm font-medium"
            >
              + Scan new receipt
            </button>
          </div>
        </div>
      </div>

      {/* Chatbot Toggle Button */}
      <button
        onClick={() => setIsChatbotOpen(true)}
        className="fixed bottom-6 right-6 w-14 h-14 rounded-full netflix-gradient shadow-glow hover:shadow-glow-lg hover:scale-110 transition-all flex items-center justify-center z-40"
        aria-label="Open AI Financial Coach"
      >
        <svg
          width="24"
          height="24"
          viewBox="0 0 24 24"
          fill="none"
          stroke="white"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        </svg>
      </button>

      {/* Chatbot Component */}
      <Chatbot isOpen={isChatbotOpen} onClose={() => setIsChatbotOpen(false)} />
    </div>
  );
};

export default DashboardPage;
