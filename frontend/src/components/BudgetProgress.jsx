import React, { useState, useEffect } from "react";
import axios from "axios";

const BudgetProgress = () => {
  const [budgets, setBudgets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchBudgets();
  }, []);

  const fetchBudgets = async () => {
    try {
      setLoading(true);
      const response = await axios.get(
        `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/budgets/progress`,
        { withCredentials: true }
      );
      setBudgets(response.data.budgets || []);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load budgets");
      console.error("Error fetching budgets:", err);
    } finally {
      setLoading(false);
    }
  };

  const getProgressColor = (percentage) => {
    if (percentage >= 100) return { bg: "bg-red-500/20", bar: "bg-red-500", text: "text-red-400" };
    if (percentage >= 90) return { bg: "bg-orange-500/20", bar: "bg-orange-500", text: "text-orange-400" };
    if (percentage >= 70) return { bg: "bg-amber-500/20", bar: "bg-amber-500", text: "text-amber-400" };
    return { bg: "bg-emerald-500/20", bar: "bg-emerald-500", text: "text-emerald-400" };
  };

  const getStatusLabel = (percentage) => {
    if (percentage >= 100) return "Over Budget";
    if (percentage >= 90) return "Critical";
    if (percentage >= 70) return "Warning";
    return "On Track";
  };

  if (loading) {
    return (
      <div className="bg-[#111118] rounded-2xl border border-[rgba(255,255,255,0.06)] p-6">
        <div className="flex items-center justify-center py-8">
          <svg
            className="animate-spin h-6 w-6 text-[#C8F135]"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <circle className="opacity-25" cx="12" cy="12" r="10" />
            <path
              className="opacity-75"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
              fill="currentColor"
            />
          </svg>
          <span className="ml-3 text-[#555566]">Loading budgets...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-[#111118] rounded-2xl border border-[rgba(255,255,255,0.06)] p-6">
        <div className="text-center py-8">
          <p className="text-red-400 mb-3">{error}</p>
          <button
            onClick={fetchBudgets}
            className="text-sm text-[#C8F135] hover:text-[#D4F55A] transition-colors"
          >
            Try again
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-[#111118] rounded-2xl border border-[rgba(255,255,255,0.06)] overflow-hidden">
      <div className="px-6 py-5 border-b border-[rgba(255,255,255,0.05)]">
        <h2 className="font-display font-bold text-white text-lg">Budget Progress</h2>
      </div>

      <div className="p-6">
        {budgets.length === 0 ? (
          <div className="text-center py-8">
            <svg
              className="w-12 h-12 mx-auto mb-3 opacity-30 text-[#555566]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
            >
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            <p className="text-[#555566] text-sm">No budgets set yet</p>
          </div>
        ) : (
          <div className="space-y-5">
            {budgets.map((budget, idx) => {
              const colors = getProgressColor(budget.percentage_used || 0);
              const percentage = Math.min(budget.percentage_used || 0, 100);

              return (
                <div key={idx} className="space-y-2">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium text-white">{budget.category}</p>
                      <p className="text-xs text-[#555566] mt-0.5">
                        ₹{budget.used_amount?.toLocaleString("en-IN") || "0"} of ₹
                        {budget.monthly_limit?.toLocaleString("en-IN") || "0"}
                      </p>
                    </div>
                    <div className="text-right">
                      <span className={`text-xs px-2 py-1 rounded-full ${colors.bg} ${colors.text} font-medium`}>
                        {getStatusLabel(budget.percentage_used || 0)}
                      </span>
                      <p className="text-xs text-[#555566] mt-1">
                        {(budget.percentage_used || 0).toFixed(1)}%
                      </p>
                    </div>
                  </div>

                  {/* Progress Bar */}
                  <div className="h-2 bg-[#1A1A24] rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all duration-700 ${colors.bar}`}
                      style={{ width: `${percentage}%` }}
                    />
                  </div>

                  {/* Additional Info */}
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-[#555566]">
                      Remaining: ₹{budget.remaining_amount?.toLocaleString("en-IN") || "0"}
                    </span>
                    {budget.projected_month_end_usage !== undefined && (
                      <span className="text-[#555566]">
                        Projected: ₹{budget.projected_month_end_usage?.toLocaleString("en-IN") || "0"}
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

export default BudgetProgress;
