import React, { useState, useEffect } from "react";
import axios from "axios";

const PredictionsCard = () => {
  const [predictions, setPredictions] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchPredictions();
  }, []);

  const fetchPredictions = async () => {
    try {
      setLoading(true);
      const response = await axios.get(
        `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/coach/summary`,
        { withCredentials: true }
      );
      setPredictions(response.data.predictions || null);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load predictions");
      console.error("Error fetching predictions:", err);
    } finally {
      setLoading(false);
    }
  };

  const getConfidenceConfig = (confidence) => {
    switch (confidence?.toLowerCase()) {
      case "high":
        return {
          bg: "bg-emerald-500/10",
          text: "text-emerald-400",
          label: "High Confidence",
        };
      case "medium":
        return {
          bg: "bg-amber-500/10",
          text: "text-amber-400",
          label: "Medium Confidence",
        };
      case "low":
        return {
          bg: "bg-red-500/10",
          text: "text-red-400",
          label: "Low Confidence",
        };
      default:
        return {
          bg: "bg-[#555566]/10",
          text: "text-[#555566]",
          label: "Unknown",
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
          <span className="ml-3 text-[#555566]">Loading predictions...</span>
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
            onClick={fetchPredictions}
            className="text-sm text-[#C8F135] hover:text-[#D4F55A] transition-colors"
          >
            Try again
          </button>
        </div>
      </div>
    );
  }

  if (!predictions) {
    return (
      <div className="bg-[#111118] rounded-2xl border border-[rgba(255,255,255,0.06)] p-6">
        <div className="text-center py-8">
          <svg
            className="w-12 h-12 mx-auto mb-3 opacity-30 text-[#555566]"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
          >
            <circle cx="12" cy="12" r="10" />
            <polyline points="12 6 12 12 16 14" />
          </svg>
          <p className="text-[#555566] text-sm">No predictions available</p>
          <p className="text-[#555566] text-xs mt-1">Add more expenses to see predictions</p>
        </div>
      </div>
    );
  }

  const confidenceConfig = getConfidenceConfig(predictions.confidence);

  return (
    <div className="bg-[#111118] rounded-2xl border border-[rgba(255,255,255,0.06)] overflow-hidden">
      <div className="px-6 py-5 border-b border-[rgba(255,255,255,0.05)]">
        <h2 className="font-display font-bold text-white text-lg">Spending Predictions</h2>
      </div>

      <div className="p-6 space-y-4">
        {/* Month-End Prediction */}
        <div className="bg-gradient-to-br from-[rgba(200,241,53,0.08)] to-transparent rounded-xl p-5 border border-[rgba(200,241,53,0.15)]">
          <div className="flex items-start justify-between mb-3">
            <div>
              <p className="text-xs text-[#555566] uppercase tracking-wider mb-1">
                Predicted Month-End Total
              </p>
              <p className="text-3xl font-bold text-white font-mono">
                ₹{predictions.month_end_total?.toLocaleString("en-IN") || "0"}
              </p>
            </div>
            <svg
              className="w-8 h-8 text-[#C8F135] opacity-50"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <polyline points="23 6 13.5 15.5 8.5 10.5 1 18" />
              <polyline points="17 6 23 6 23 12" />
            </svg>
          </div>

          {/* Confidence Badge */}
          <div className="flex items-center gap-2">
            <span className={`text-xs px-2.5 py-1 rounded-full ${confidenceConfig.bg} ${confidenceConfig.text} font-medium`}>
              {confidenceConfig.label}
            </span>
            {predictions.days_remaining !== undefined && (
              <span className="text-xs text-[#555566]">
                {predictions.days_remaining} days remaining
              </span>
            )}
          </div>
        </div>

        {/* Additional Predictions */}
        {predictions.next_week_estimated && (
          <div className="bg-[rgba(255,255,255,0.02)] rounded-xl p-4 border border-[rgba(255,255,255,0.05)]">
            <p className="text-xs text-[#555566] uppercase tracking-wider mb-2">Next Week Estimate</p>
            <p className="text-xl font-bold text-white font-mono">
              ₹{predictions.next_week_estimated?.toLocaleString("en-IN") || "0"}
            </p>
          </div>
        )}

        {/* Top Spending Category Prediction */}
        {predictions.top_category && (
          <div className="bg-[rgba(255,255,255,0.02)] rounded-xl p-4 border border-[rgba(255,255,255,0.05)]">
            <p className="text-xs text-[#555566] uppercase tracking-wider mb-2">
              Highest Spending Category
            </p>
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-white">{predictions.top_category}</p>
              {predictions.top_category_amount && (
                <p className="text-sm font-mono text-[#C8F135]">
                  ₹{predictions.top_category_amount?.toLocaleString("en-IN")}
                </p>
              )}
            </div>
          </div>
        )}

        {/* Budget Warnings */}
        {predictions.budget_warnings && predictions.budget_warnings.length > 0 && (
          <div className="bg-red-500/5 rounded-xl p-4 border border-red-500/20">
            <p className="text-xs text-red-400 uppercase tracking-wider mb-2 flex items-center gap-2">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
                <line x1="12" y1="9" x2="12" y2="13" />
                <line x1="12" y1="17" x2="12.01" y2="17" />
              </svg>
              Budget Warnings
            </p>
            <div className="space-y-1">
              {predictions.budget_warnings.map((warning, idx) => (
                <p key={idx} className="text-xs text-[#8888AA]">
                  • {warning}
                </p>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default PredictionsCard;
