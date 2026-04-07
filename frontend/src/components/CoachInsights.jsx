import React, { useState, useEffect } from "react";
import axios from "axios";

const CoachInsights = () => {
  const [insights, setInsights] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchInsights();
  }, []);

  const fetchInsights = async () => {
    try {
      setLoading(true);
      const response = await axios.get(
        `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/coach/summary`,
        { withCredentials: true }
      );
      setInsights(response.data.recent_insights || null);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load insights");
      console.error("Error fetching insights:", err);
    } finally {
      setLoading(false);
    }
  };

  const getInsightIcon = (type) => {
    switch (type) {
      case "warning":
        return (
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
            <line x1="12" y1="9" x2="12" y2="13" />
            <line x1="12" y1="17" x2="12.01" y2="17" />
          </svg>
        );
      case "suggestion":
        return (
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" />
            <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3" />
            <line x1="12" y1="17" x2="12.01" y2="17" />
          </svg>
        );
      case "tip":
        return (
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M9 18h6" />
            <path d="M10 22h4" />
            <path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14" />
          </svg>
        );
      default:
        return (
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="16" x2="12" y2="12" />
            <line x1="12" y1="8" x2="12.01" y2="8" />
          </svg>
        );
    }
  };

  const getInsightConfig = (type) => {
    switch (type) {
      case "warning":
        return {
          bg: "bg-red-500/10",
          border: "border-red-500/30",
          iconBg: "bg-red-500/20",
          iconColor: "text-red-400",
          textColor: "text-red-400",
        };
      case "suggestion":
        return {
          bg: "bg-blue-500/10",
          border: "border-blue-500/30",
          iconBg: "bg-blue-500/20",
          iconColor: "text-blue-400",
          textColor: "text-blue-400",
        };
      case "tip":
        return {
          bg: "bg-[rgba(200,241,53,0.08)]",
          border: "border-[rgba(200,241,53,0.2)]",
          iconBg: "bg-[rgba(200,241,53,0.15)]",
          iconColor: "text-[#C8F135]",
          textColor: "text-[#C8F135]",
        };
      default:
        return {
          bg: "bg-[rgba(255,255,255,0.03)]",
          border: "border-[rgba(255,255,255,0.1)]",
          iconBg: "bg-[rgba(255,255,255,0.1)]",
          iconColor: "text-[#8888AA]",
          textColor: "text-[#8888AA]",
        };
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
          <span className="ml-3 text-[#555566]">Loading insights...</span>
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
            onClick={fetchInsights}
            className="text-sm text-[#C8F135] hover:text-[#D4F55A] transition-colors"
          >
            Try again
          </button>
        </div>
      </div>
    );
  }

  // Combine all insights and take top 3
  const allInsights = [];
  if (insights?.warnings) {
    allInsights.push(...insights.warnings.map((text) => ({ type: "warning", text })));
  }
  if (insights?.suggestions) {
    allInsights.push(...insights.suggestions.map((text) => ({ type: "suggestion", text })));
  }
  if (insights?.optimization_tips) {
    allInsights.push(...insights.optimization_tips.map((text) => ({ type: "tip", text })));
  }

  const topInsights = allInsights.slice(0, 3);

  return (
    <div className="bg-[#111118] rounded-2xl border border-[rgba(255,255,255,0.06)] overflow-hidden">
      <div className="px-6 py-5 border-b border-[rgba(255,255,255,0.05)]">
        <h2 className="font-display font-bold text-white text-lg">AI Coach Insights</h2>
      </div>

      <div className="p-6">
        {topInsights.length === 0 ? (
          <div className="text-center py-8">
            <svg
              className="w-12 h-12 mx-auto mb-3 opacity-30 text-[#555566]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
            >
              <path d="M9 18h6" />
              <path d="M10 22h4" />
              <path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14" />
            </svg>
            <p className="text-[#555566] text-sm">No insights available yet</p>
            <p className="text-[#555566] text-xs mt-1">Add more expenses to get personalized advice</p>
          </div>
        ) : (
          <div className="space-y-3">
            {topInsights.map((insight, idx) => {
              const config = getInsightConfig(insight.type);

              return (
                <div
                  key={idx}
                  className={`${config.bg} border ${config.border} rounded-xl p-4 transition-all hover:scale-[1.01]`}
                >
                  <div className="flex items-start gap-3">
                    <div className={`${config.iconBg} rounded-lg p-2 flex-shrink-0`}>
                      <span className={config.iconColor}>{getInsightIcon(insight.type)}</span>
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className={`text-xs uppercase tracking-wider font-semibold mb-1 ${config.textColor}`}>
                        {insight.type}
                      </p>
                      <p className="text-sm text-white leading-relaxed">{insight.text}</p>
                    </div>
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

export default CoachInsights;
