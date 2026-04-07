import React, { useState, useEffect } from "react";
import axios from "axios";

const DashboardSummary = () => {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchSummary();
  }, []);

  const fetchSummary = async () => {
    try {
      setLoading(true);
      const response = await axios.get(
        `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/coach/summary`,
        { withCredentials: true }
      );
      setSummary(response.data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load summary");
      console.error("Error fetching summary:", err);
    } finally {
      setLoading(false);
    }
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
          <span className="ml-3 text-[#555566]">Loading summary...</span>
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
            onClick={fetchSummary}
            className="text-sm text-[#C8F135] hover:text-[#D4F55A] transition-colors"
          >
            Try again
          </button>
        </div>
      </div>
    );
  }

  if (!summary) return null;

  const getTrendIcon = (trend) => {
    if (trend > 0) {
      return (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <polyline points="23 6 13.5 15.5 8.5 10.5 1 18" />
          <polyline points="17 6 23 6 23 12" />
        </svg>
      );
    } else if (trend < 0) {
      return (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <polyline points="23 18 13.5 8.5 8.5 13.5 1 6" />
          <polyline points="17 18 23 18 23 12" />
        </svg>
      );
    }
    return null;
  };

  const getHealthColor = (score) => {
    if (score >= 80) return "text-emerald-400";
    if (score >= 60) return "text-[#C8F135]";
    if (score >= 40) return "text-amber-400";
    return "text-red-400";
  };

  return (
    <div className="bg-[#111118] rounded-2xl border border-[rgba(255,255,255,0.06)] overflow-hidden">
      <div className="px-6 py-5 border-b border-[rgba(255,255,255,0.05)]">
        <h2 className="font-display font-bold text-white text-lg">Financial Summary</h2>
      </div>

      <div className="p-6 space-y-6">
        {/* Spending Totals */}
        <div className="grid grid-cols-3 gap-4">
          <div>
            <p className="text-xs text-[#555566] uppercase tracking-wider mb-2">Monthly</p>
            <p className="text-2xl font-bold text-white font-mono">
              ₹{summary.monthly_total?.toLocaleString("en-IN") || "0"}
            </p>
          </div>
          <div>
            <p className="text-xs text-[#555566] uppercase tracking-wider mb-2">Weekly</p>
            <p className="text-2xl font-bold text-white font-mono">
              ₹{summary.weekly_total?.toLocaleString("en-IN") || "0"}
            </p>
          </div>
          <div>
            <p className="text-xs text-[#555566] uppercase tracking-wider mb-2">Daily</p>
            <p className="text-2xl font-bold text-white font-mono">
              ₹{summary.daily_average?.toLocaleString("en-IN") || "0"}
            </p>
          </div>
        </div>

        {/* Financial Health Score */}
        <div className="bg-[rgba(200,241,53,0.05)] rounded-xl p-4 border border-[rgba(200,241,53,0.1)]">
          <div className="flex items-center justify-between mb-3">
            <p className="text-xs text-[#555566] uppercase tracking-wider">Financial Health</p>
            {summary.health_score_trend !== undefined && (
              <div
                className={`flex items-center gap-1 ${
                  summary.health_score_trend > 0
                    ? "text-emerald-400"
                    : summary.health_score_trend < 0
                    ? "text-red-400"
                    : "text-[#555566]"
                }`}
              >
                {getTrendIcon(summary.health_score_trend)}
                <span className="text-xs font-mono">
                  {Math.abs(summary.health_score_trend || 0).toFixed(1)}%
                </span>
              </div>
            )}
          </div>
          <div className="flex items-end gap-3">
            <p className={`text-4xl font-bold font-mono ${getHealthColor(summary.health_score || 0)}`}>
              {summary.health_score || 0}
            </p>
            <p className="text-[#555566] text-sm mb-1">/100</p>
          </div>
        </div>

        {/* Top Categories */}
        <div>
          <p className="text-xs text-[#555566] uppercase tracking-wider mb-3">Top Spending Categories</p>
          <div className="space-y-3">
            {summary.top_categories?.slice(0, 3).map((cat, idx) => (
              <div key={idx} className="flex items-center justify-between">
                <div className="flex items-center gap-3 flex-1">
                  <div
                    className="w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold"
                    style={{
                      backgroundColor: `${getCategoryColor(cat.category)}20`,
                      color: getCategoryColor(cat.category),
                    }}
                  >
                    {cat.category[0]}
                  </div>
                  <div className="flex-1">
                    <p className="text-sm text-white font-medium">{cat.category}</p>
                    <div className="h-1.5 bg-[#1A1A24] rounded-full overflow-hidden mt-1.5">
                      <div
                        className="h-full rounded-full transition-all duration-500"
                        style={{
                          width: `${cat.percentage || 0}%`,
                          backgroundColor: getCategoryColor(cat.category),
                        }}
                      />
                    </div>
                  </div>
                </div>
                <div className="text-right ml-4">
                  <p className="text-sm font-mono text-white">₹{cat.total?.toLocaleString("en-IN") || "0"}</p>
                  <p className="text-xs text-[#555566]">{cat.percentage?.toFixed(1) || "0"}%</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

// Helper function for category colors
const getCategoryColor = (category) => {
  const colors = {
    "Food & Dining": "#F59E0B",
    Food: "#F59E0B",
    Electronics: "#3B82F6",
    Transport: "#8B5CF6",
    Accommodation: "#EC4899",
    Subscriptions: "#14B8A6",
    Healthcare: "#EF4444",
    Shopping: "#F97316",
    Bills: "#06B6D4",
    Entertainment: "#A855F7",
    Education: "#10B981",
  };
  return colors[category] || "#8888AA";
};

export default DashboardSummary;
