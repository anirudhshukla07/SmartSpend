import React, { useState, useEffect } from "react";
import { budgetService } from "../services/api";
import Button from "../components/Button";
import Input from "../components/Input";

const CATEGORIES = [
  "Food",
  "Transport",
  "Shopping",
  "Entertainment",
  "Bills",
  "Healthcare",
  "Education",
  "Other",
];

const Budgets = () => {
  const [budgets, setBudgets] = useState([]);
  const [budgetProgress, setBudgetProgress] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [editingBudget, setEditingBudget] = useState(null);

  // Form state
  const [formData, setFormData] = useState({
    category: "",
    monthly_limit: "",
    start_date: new Date().toISOString().split("T")[0],
  });

  useEffect(() => {
    fetchBudgets();
  }, []);

  const fetchBudgets = async () => {
    try {
      setLoading(true);
      const [budgetsData, progressData] = await Promise.all([
        budgetService.getAll(),
        budgetService.getProgress(),
      ]);
      setBudgets(budgetsData.budgets || []);
      setBudgetProgress(progressData.budgets || []);
      setError(null);
    } catch (err) {
      setError(err.message || "Failed to load budgets");
    } finally {
      setLoading(false);
    }
  };

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingBudget) {
        await budgetService.update(editingBudget.id, {
          ...formData,
          monthly_limit: parseFloat(formData.monthly_limit),
        });
      } else {
        await budgetService.create({
          ...formData,
          monthly_limit: parseFloat(formData.monthly_limit),
        });
      }
      setFormData({
        category: "",
        monthly_limit: "",
        start_date: new Date().toISOString().split("T")[0],
      });
      setShowCreateForm(false);
      setEditingBudget(null);
      fetchBudgets();
    } catch (err) {
      setError(err.message || "Failed to save budget");
    }
  };

  const handleEdit = (budget) => {
    setEditingBudget(budget);
    setFormData({
      category: budget.category,
      monthly_limit: budget.monthly_limit.toString(),
      start_date: budget.start_date,
    });
    setShowCreateForm(true);
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Are you sure you want to delete this budget?")) {
      return;
    }
    try {
      await budgetService.delete(id);
      fetchBudgets();
    } catch (err) {
      setError(err.message || "Failed to delete budget");
    }
  };

  const handleCancel = () => {
    setShowCreateForm(false);
    setEditingBudget(null);
    setFormData({
      category: "",
      monthly_limit: "",
      start_date: new Date().toISOString().split("T")[0],
    });
  };

  const getProgressColor = (percentageUsed) => {
    if (percentageUsed >= 100) return "bg-red-500";
    if (percentageUsed >= 90) return "bg-orange-500";
    if (percentageUsed >= 70) return "bg-yellow-500";
    return "bg-green-500";
  };

  const getAlertMessage = (budget) => {
    const percentage = (budget.used_amount / budget.monthly_limit) * 100;
    if (percentage >= 100) {
      return {
        type: "critical",
        message: "Budget exceeded!",
        color: "text-red-500",
      };
    }
    if (percentage >= 80) {
      return {
        type: "warning",
        message: "Approaching budget limit",
        color: "text-yellow-500",
      };
    }
    return null;
  };

  if (loading) {
    return (
      <div className="p-6">
        <div className="text-gray-400">Loading budgets...</div>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-white">Budget Management</h1>
        <Button
          onClick={() => setShowCreateForm(!showCreateForm)}
          className="bg-blue-600 hover:bg-blue-700"
        >
          {showCreateForm ? "Cancel" : "Create Budget"}
        </Button>
      </div>

      {error && (
        <div className="mb-4 p-4 bg-red-900/20 border border-red-500 rounded-lg text-red-400">
          {error}
        </div>
      )}

      {/* Create/Edit Form */}
      {showCreateForm && (
        <div className="mb-6 p-6 bg-gray-800 rounded-lg border border-gray-700">
          <h2 className="text-xl font-semibold text-white mb-4">
            {editingBudget ? "Edit Budget" : "Create New Budget"}
          </h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Category
              </label>
              <select
                name="category"
                value={formData.category}
                onChange={handleInputChange}
                required
                className="w-full px-4 py-2 bg-gray-900 border border-gray-700 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="">Select a category</option>
                {CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Monthly Limit ($)
              </label>
              <Input
                type="number"
                name="monthly_limit"
                value={formData.monthly_limit}
                onChange={handleInputChange}
                required
                min="0"
                step="0.01"
                placeholder="Enter monthly limit"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Start Date
              </label>
              <Input
                type="date"
                name="start_date"
                value={formData.start_date}
                onChange={handleInputChange}
                required
              />
            </div>

            <div className="flex gap-3">
              <Button type="submit" className="bg-blue-600 hover:bg-blue-700">
                {editingBudget ? "Update Budget" : "Create Budget"}
              </Button>
              <Button
                type="button"
                onClick={handleCancel}
                className="bg-gray-700 hover:bg-gray-600"
              >
                Cancel
              </Button>
            </div>
          </form>
        </div>
      )}

      {/* Budget List */}
      <div className="space-y-4">
        {budgetProgress.length === 0 ? (
          <div className="text-center py-12 text-gray-400">
            <p className="text-lg">No budgets created yet</p>
            <p className="text-sm mt-2">
              Click "Create Budget" to set up your first budget
            </p>
          </div>
        ) : (
          budgetProgress.map((budget) => {
            const percentageUsed = budget.percentage_used || 0;
            const remaining = budget.remaining_amount || 0;
            const alert = getAlertMessage(budget);
            const daysRemaining = budget.days_remaining || 0;
            const projectedUsage = budget.projected_month_end_usage || 0;

            return (
              <div
                key={budget.id}
                className="p-6 bg-gray-800 rounded-lg border border-gray-700 hover:border-gray-600 transition-colors"
              >
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <h3 className="text-xl font-semibold text-white">
                      {budget.category}
                    </h3>
                    <p className="text-sm text-gray-400 mt-1">
                      Started: {new Date(budget.start_date).toLocaleDateString()}
                      {daysRemaining > 0 && (
                        <span className="ml-3">
                          • {daysRemaining} days remaining
                        </span>
                      )}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleEdit(budget)}
                      className="px-3 py-1 text-sm bg-gray-700 hover:bg-gray-600 text-white rounded transition-colors"
                    >
                      Edit
                    </button>
                    <button
                      onClick={() => handleDelete(budget.id)}
                      className="px-3 py-1 text-sm bg-red-900/30 hover:bg-red-900/50 text-red-400 rounded transition-colors"
                    >
                      Delete
                    </button>
                  </div>
                </div>

                {/* Alert Message */}
                {alert && (
                  <div
                    className={`mb-3 px-3 py-2 rounded-lg text-sm font-medium ${
                      alert.type === "critical"
                        ? "bg-red-900/20 border border-red-500/30"
                        : "bg-yellow-900/20 border border-yellow-500/30"
                    } ${alert.color}`}
                  >
                    {alert.type === "critical" ? "🚨" : "⚠️"} {alert.message}
                  </div>
                )}

                {/* Progress Bar */}
                <div className="mb-4">
                  <div className="flex justify-between text-sm text-gray-400 mb-2">
                    <span>
                      ${budget.used_amount.toFixed(2)} / $
                      {budget.monthly_limit.toFixed(2)}
                    </span>
                    <span className="font-semibold">{percentageUsed.toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-gray-700 rounded-full h-4 overflow-hidden shadow-inner">
                    <div
                      className={`h-full ${getProgressColor(
                        percentageUsed
                      )} transition-all duration-500 ease-out relative`}
                      style={{ width: `${Math.min(percentageUsed, 100)}%` }}
                    >
                      <div className="absolute inset-0 bg-gradient-to-r from-transparent to-white/20" />
                    </div>
                  </div>
                </div>

                {/* Budget Stats */}
                <div className="grid grid-cols-3 gap-4 text-sm">
                  <div className="bg-gray-900/50 p-3 rounded-lg">
                    <p className="text-gray-400 text-xs mb-1">Remaining</p>
                    <p
                      className={`font-semibold text-lg ${
                        remaining >= 0 ? "text-green-400" : "text-red-400"
                      }`}
                    >
                      ${Math.abs(remaining).toFixed(2)}
                      {remaining < 0 && (
                        <span className="text-xs ml-1">over</span>
                      )}
                    </p>
                  </div>
                  <div className="bg-gray-900/50 p-3 rounded-lg">
                    <p className="text-gray-400 text-xs mb-1">Monthly Limit</p>
                    <p className="font-semibold text-lg text-white">
                      ${budget.monthly_limit.toFixed(2)}
                    </p>
                  </div>
                  <div className="bg-gray-900/50 p-3 rounded-lg">
                    <p className="text-gray-400 text-xs mb-1">Projected</p>
                    <p
                      className={`font-semibold text-lg ${
                        projectedUsage > budget.monthly_limit
                          ? "text-orange-400"
                          : "text-blue-400"
                      }`}
                    >
                      ${projectedUsage.toFixed(2)}
                    </p>
                  </div>
                </div>

                {/* Projection Warning */}
                {projectedUsage > budget.monthly_limit && (
                  <div className="mt-3 text-xs text-orange-400 bg-orange-900/10 px-3 py-2 rounded border border-orange-500/20">
                    📊 At current pace, you may exceed this budget by $
                    {(projectedUsage - budget.monthly_limit).toFixed(2)} by month end
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};

export default Budgets;
