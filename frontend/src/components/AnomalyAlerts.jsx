import React, { useState, useEffect } from "react";
import axios from "axios";

const AnomalyAlerts = () => {
  const [anomalies, setAnomalies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchAnomalies();
  }, []);

  const fetchAnomalies = async () => {
    try {
      setLoading(true);
      const response = await axios.get(
        `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/anomalies`,
        { withCredentials: true }
      );
      setAnomalies(response.data.anomalies || []);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load anomalies");
      console.error("Error fetching anomalies:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleAcknowledge = async (anomalyId) => {
    try {
      await axios.post(
        `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/anomalies/${anomalyId}/acknowledge`,
        {},
        { withCredentials: true }
      );
      // Remove from list after acknowledging
      setAnomalies(anomalies.filter((a) => a.id !== anomalyId));
    } catch (err) {
      console.error("Error acknowledging anomaly:", err);
    }
  };

  const handleDismiss = async (anomalyId) => {
    try {
      await axios.post(
        `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/anomalies/${anomalyId}/dismiss`,
        {},
        { withCredentials: true }
      );
      // Remove from list after dismissing
      setAnomalies(anomalies.filter((a) => a.id !== anomalyId));
    } catch (err) {
      console.error("Error dismissing anomaly:", err);
    }
  };

  const getSeverityConfig = (severity) => {
    switch (severity?.toLowerCase()) {
      case "high":
        return {
          bg: "bg-red-500/10",
          border: "border-red-500/30",
          text: "text-red-400",
          icon: "🔴",
        };
      case "medium":
        return {
          bg: "bg-amber-500/10",
          border: "border-amber-500/30",
          text: "text-amber-400",
          icon: "🟡",
        };
      case "low":
        return {
          bg: "bg-blue-500/10",
          border: "border-blue-500/30",
          text: "text-blue-400",
          icon: "🔵",
        };
      default:
        return {
          bg: "bg-[#555566]/10",
          border: "border-[#555566]/30",
          text: "text-[#555566]",
          icon: "⚪",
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
          <span className="ml-3 text-[#555566]">Loading anomalies...</span>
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
            onClick={fetchAnomalies}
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
      <div className="px-6 py-5 border-b border-[rgba(255,255,255,0.05)] flex items-center justify-between">
        <h2 className="font-display font-bold text-white text-lg">Anomaly Alerts</h2>
        {anomalies.length > 0 && (
          <span className="bg-red-500/20 text-red-400 text-xs font-bold px-2.5 py-1 rounded-full">
            {anomalies.length}
          </span>
        )}
      </div>

      <div className="p-6">
        {anomalies.length === 0 ? (
          <div className="text-center py-8">
            <svg
              className="w-12 h-12 mx-auto mb-3 opacity-30 text-emerald-500"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
            >
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
              <polyline points="22 4 12 14.01 9 11.01" />
            </svg>
            <p className="text-[#555566] text-sm">No anomalies detected</p>
            <p className="text-[#555566] text-xs mt-1">Your spending looks normal</p>
          </div>
        ) : (
          <div className="space-y-3">
            {anomalies.map((anomaly, idx) => {
              const config = getSeverityConfig(anomaly.severity);

              return (
                <div
                  key={idx}
                  className={`${config.bg} border ${config.border} rounded-xl p-4 transition-all hover:scale-[1.01]`}
                >
                  <div className="flex items-start gap-3">
                    <span className="text-xl flex-shrink-0 mt-0.5">{config.icon}</span>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between gap-2 mb-2">
                        <div>
                          <p className="text-sm font-medium text-white">
                            {anomaly.expense?.merchant || "Unknown Merchant"}
                          </p>
                          <p className="text-xs text-[#555566] mt-0.5">
                            {anomaly.anomaly_type} · {anomaly.expense?.date || "Unknown date"}
                          </p>
                        </div>
                        <span className={`text-sm font-mono font-bold ${config.text}`}>
                          ₹{anomaly.expense?.amount?.toLocaleString("en-IN") || "0"}
                        </span>
                      </div>

                      <p className="text-xs text-[#8888AA] mb-3">{anomaly.reason}</p>

                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => handleAcknowledge(anomaly.id)}
                          className="text-xs px-3 py-1.5 rounded-lg bg-[rgba(200,241,53,0.1)] text-[#C8F135] hover:bg-[rgba(200,241,53,0.2)] transition-colors font-medium"
                        >
                          Acknowledge
                        </button>
                        <button
                          onClick={() => handleDismiss(anomaly.id)}
                          className="text-xs px-3 py-1.5 rounded-lg bg-[rgba(255,255,255,0.05)] text-[#8888AA] hover:bg-[rgba(255,255,255,0.1)] transition-colors font-medium"
                        >
                          Dismiss
                        </button>
                      </div>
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

export default AnomalyAlerts;
