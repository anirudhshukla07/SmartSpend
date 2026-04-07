import React, { useState, useEffect } from "react";
import axios from "axios";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";

const SpendingChart = () => {
  const [chartData, setChartData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchTrendData();
  }, []);

  const fetchTrendData = async () => {
    try {
      setLoading(true);
      const response = await axios.get(
        `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/analytics/trends`,
        { withCredentials: true }
      );
      
      // Transform data for recharts
      const trends = response.data.daily_spending || [];
      const formattedData = trends.map((item) => ({
        date: item.date,
        amount: item.amount || 0,
      }));
      
      setChartData(formattedData);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load trend data");
      console.error("Error fetching trends:", err);
    } finally {
      setLoading(false);
    }
  };

  // Custom tooltip
  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-[#0A0A0F] border border-[rgba(200,241,53,0.3)] rounded-lg px-3 py-2 shadow-lg">
          <p className="text-xs text-[#555566] mb-1">{payload[0].payload.date}</p>
          <p className="text-sm font-bold text-[#C8F135] font-mono">
            ₹{payload[0].value.toLocaleString("en-IN")}
          </p>
        </div>
      );
    }
    return null;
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
          <span className="ml-3 text-[#555566]">Loading chart...</span>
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
            onClick={fetchTrendData}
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
        <h2 className="font-display font-bold text-white text-lg">Spending Trend</h2>
        <p className="text-xs text-[#555566] mt-1">Last 30 days</p>
      </div>

      <div className="p-6">
        {chartData.length === 0 ? (
          <div className="text-center py-8">
            <svg
              className="w-12 h-12 mx-auto mb-3 opacity-30 text-[#555566]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
            >
              <line x1="18" y1="20" x2="18" y2="10" />
              <line x1="12" y1="20" x2="12" y2="4" />
              <line x1="6" y1="20" x2="6" y2="14" />
            </svg>
            <p className="text-[#555566] text-sm">No trend data available</p>
            <p className="text-[#555566] text-xs mt-1">Add expenses to see your spending trends</p>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData} margin={{ top: 5, right: 5, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis
                dataKey="date"
                stroke="#555566"
                style={{ fontSize: "11px" }}
                tickFormatter={(value) => {
                  // Format date to show only day and month
                  const date = new Date(value);
                  return `${date.getDate()}/${date.getMonth() + 1}`;
                }}
              />
              <YAxis
                stroke="#555566"
                style={{ fontSize: "11px" }}
                tickFormatter={(value) => `₹${value}`}
              />
              <Tooltip content={<CustomTooltip />} />
              <Line
                type="monotone"
                dataKey="amount"
                stroke="#C8F135"
                strokeWidth={2}
                dot={{ fill: "#C8F135", r: 3 }}
                activeDot={{ r: 5, fill: "#C8F135" }}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
};

export default SpendingChart;
