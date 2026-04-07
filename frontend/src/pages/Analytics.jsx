import React, { useState, useEffect } from "react";
import { analyticsService, exportService } from "../services/api";
import { PieChart, Pie, Cell, BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from "recharts";

const COLORS = ["#8B5CF6", "#EC4899", "#F59E0B", "#10B981", "#3B82F6", "#EF4444", "#6366F1", "#14B8A6"];

const Analytics = () => {
  const [categoryData, setCategoryData] = useState([]);
  const [weekdayWeekendData, setWeekdayWeekendData] = useState(null);
  const [monthComparisonData, setMonthComparisonData] = useState(null);
  const [timeDistributionData, setTimeDistributionData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [exportLoading, setExportLoading] = useState({ csv: false, pdf: false });

  useEffect(() => {
    fetchAnalyticsData();
  }, []);

  const fetchAnalyticsData = async () => {
    try {
      setLoading(true);
      setError(null);

      const [categories, weekdayWeekend, monthComparison, timeDistribution] = await Promise.all([
        analyticsService.getCategories(),
        analyticsService.getWeekdayWeekend(),
        analyticsService.getMonthComparison(),
        analyticsService.getTimeDistribution(),
      ]);

      setCategoryData(categories.data || []);
      setWeekdayWeekendData(weekdayWeekend.data || null);
      setMonthComparisonData(monthComparison.data || null);
      setTimeDistributionData(timeDistribution.data || []);
    } catch (err) {
      setError(err.message || "Failed to load analytics data");
      console.error("Analytics error:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleExportCSV = async () => {
    try {
      setExportLoading({ ...exportLoading, csv: true });
      const blob = await exportService.exportCSV();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `expenses_${new Date().toISOString().split("T")[0]}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert("Failed to export CSV: " + (err.message || "Unknown error"));
    } finally {
      setExportLoading({ ...exportLoading, csv: false });
    }
  };

  const handleGenerateReport = async () => {
    try {
      setExportLoading({ ...exportLoading, pdf: true });
      const blob = await exportService.generateMonthlyReport();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `monthly_report_${new Date().toISOString().split("T")[0]}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert("Failed to generate report: " + (err.message || "Unknown error"));
    } finally {
      setExportLoading({ ...exportLoading, pdf: false });
    }
  };

  if (loading) {
    return (
      <div className="p-6 flex items-center justify-center min-h-screen">
        <div className="text-gray-400">Loading analytics...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6">
        <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-4 text-red-400">
          {error}
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header with Export Buttons */}
      <div className="flex justify-between items-center">
        <h1 className="text-2xl font-bold text-white">Analytics & Reports</h1>
        <div className="flex gap-3">
          <button
            onClick={handleExportCSV}
            disabled={exportLoading.csv}
            className="px-4 py-2 bg-purple-600 hover:bg-purple-700 disabled:bg-purple-600/50 text-white rounded-lg transition-colors"
          >
            {exportLoading.csv ? "Exporting..." : "Export CSV"}
          </button>
          <button
            onClick={handleGenerateReport}
            disabled={exportLoading.pdf}
            className="px-4 py-2 bg-pink-600 hover:bg-pink-700 disabled:bg-pink-600/50 text-white rounded-lg transition-colors"
          >
            {exportLoading.pdf ? "Generating..." : "Generate Monthly Report"}
          </button>
        </div>
      </div>

      {/* Category Breakdown Pie Chart */}
      <div className="bg-[#1A1A24] rounded-lg p-6 border border-gray-800">
        <h2 className="text-xl font-semibold text-white mb-4">Category Breakdown</h2>
        {categoryData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={categoryData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ category, percentage }) => `${category}: ${percentage}%`}
                outerRadius={100}
                fill="#8884d8"
                dataKey="percentage"
              >
                {categoryData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ backgroundColor: "#1A1A24", border: "1px solid #374151" }}
                labelStyle={{ color: "#fff" }}
              />
            </PieChart>
          </ResponsiveContainer>
        ) : (
          <div className="text-gray-400 text-center py-8">No category data available</div>
        )}
      </div>

      {/* Weekday vs Weekend Comparison */}
      <div className="bg-[#1A1A24] rounded-lg p-6 border border-gray-800">
        <h2 className="text-xl font-semibold text-white mb-4">Weekday vs Weekend Spending</h2>
        {weekdayWeekendData ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart
              data={[
                { name: "Weekday", amount: weekdayWeekendData.weekday_total },
                { name: "Weekend", amount: weekdayWeekendData.weekend_total },
              ]}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="name" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip
                contentStyle={{ backgroundColor: "#1A1A24", border: "1px solid #374151" }}
                labelStyle={{ color: "#fff" }}
              />
              <Bar dataKey="amount" fill="#8B5CF6" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="text-gray-400 text-center py-8">No weekday/weekend data available</div>
        )}
      </div>

      {/* Month-over-Month Comparison */}
      <div className="bg-[#1A1A24] rounded-lg p-6 border border-gray-800">
        <h2 className="text-xl font-semibold text-white mb-4">Month-over-Month Comparison</h2>
        {monthComparisonData ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart
              data={[
                { name: monthComparisonData.current_month_name, amount: monthComparisonData.current_month_total },
                { name: monthComparisonData.previous_month_name, amount: monthComparisonData.previous_month_total },
              ]}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="name" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip
                contentStyle={{ backgroundColor: "#1A1A24", border: "1px solid #374151" }}
                labelStyle={{ color: "#fff" }}
              />
              <Bar dataKey="amount" fill="#EC4899" />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="text-gray-400 text-center py-8">No month comparison data available</div>
        )}
        {monthComparisonData && (
          <div className="mt-4 text-gray-400 text-sm">
            Change: {monthComparisonData.change > 0 ? "+" : ""}
            {monthComparisonData.change.toFixed(2)}% from previous month
          </div>
        )}
      </div>

      {/* Time-of-Day Distribution */}
      <div className="bg-[#1A1A24] rounded-lg p-6 border border-gray-800">
        <h2 className="text-xl font-semibold text-white mb-4">Spending by Time of Day</h2>
        {timeDistributionData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={timeDistributionData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="hour" stroke="#9CA3AF" label={{ value: "Hour of Day", position: "insideBottom", offset: -5 }} />
              <YAxis stroke="#9CA3AF" />
              <Tooltip
                contentStyle={{ backgroundColor: "#1A1A24", border: "1px solid #374151" }}
                labelStyle={{ color: "#fff" }}
              />
              <Line type="monotone" dataKey="total" stroke="#10B981" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div className="text-gray-400 text-center py-8">No time distribution data available</div>
        )}
      </div>
    </div>
  );
};

export default Analytics;
