import React, { createContext, useContext, useState, useCallback, useEffect } from "react";
import { expenseService, uploadService, analyticsService } from "../services/api";

const ExpenseContext = createContext(null);

export const ExpenseProvider = ({ children }) => {
  const [expenses, setExpenses] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [analytics, setAnalytics] = useState({
    totalSpending: 0,
    categorySummary: [],
    monthlySummary: [],
  });

  const fetchExpenses = useCallback(async () => {
    try {
      const data = await expenseService.getAll();
      const formattedExpenses = data.map((exp) => ({
        id: exp.id,
        date: exp.expense_date || new Date().toISOString().split("T")[0],
        amount: parseFloat(exp.amount) || 0,
        category: exp.category || "Uncategorized",
        vendor: exp.merchant || "Unknown",
        status: exp.confidence_score > 0.7 ? "verified" : "pending",
        confidence: exp.confidence_score,
        rawText: exp.raw_text,
      }));
      setExpenses(formattedExpenses);
    } catch (error) {
      console.error("Failed to fetch expenses:", error);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchAnalytics = useCallback(async () => {
    try {
      const [total, categories, monthly] = await Promise.all([
        analyticsService.getTotalSpending(),
        analyticsService.getCategorySummary(),
        analyticsService.getMonthlySummary(),
      ]);
      setAnalytics({
        totalSpending: total.total_spending || 0,
        categorySummary: categories.categories || [],
        monthlySummary: monthly.months || [],
      });
    } catch (error) {
      console.error("Failed to fetch analytics:", error);
    }
  }, []);

  useEffect(() => {
    fetchExpenses();
    fetchAnalytics();
  }, [fetchExpenses, fetchAnalytics]);

  const uploadReceipt = useCallback(async (file, onProgress) => {
    setUploading(true);
    try {
      const result = await uploadService.uploadReceipt(file, onProgress);
      const newExpense = {
        id: result.saved_expense.id,
        date: result.saved_expense.expense_date || new Date().toISOString().split("T")[0],
        amount: parseFloat(result.saved_expense.amount) || 0,
        category: result.saved_expense.category || "Uncategorized",
        vendor: result.saved_expense.merchant || "Unknown",
        status: result.saved_expense.confidence_score > 0.7 ? "verified" : "pending",
        confidence: result.saved_expense.confidence_score,
      };
      setExpenses((prev) => [newExpense, ...prev]);
      await fetchAnalytics();
      setUploading(false);
      return newExpense;
    } catch (error) {
      setUploading(false);
      throw error;
    }
  }, [fetchAnalytics]);

  const deleteExpense = useCallback(async (id) => {
    try {
      await expenseService.delete(id);
      setExpenses((prev) => prev.filter((e) => e.id !== id));
      await fetchAnalytics();
    } catch (error) {
      console.error("Failed to delete expense:", error);
      throw error;
    }
  }, [fetchAnalytics]);

  const totalExpenses = expenses.reduce((sum, e) => sum + e.amount, 0);
  const currentMonth = new Date().toISOString().slice(0, 7);
  const monthlyExpenses = expenses
    .filter((e) => e.date?.startsWith(currentMonth))
    .reduce((sum, e) => sum + e.amount, 0);

  return (
    <ExpenseContext.Provider 
      value={{ 
        expenses, 
        uploading, 
        loading,
        uploadReceipt, 
        deleteExpense,
        totalExpenses, 
        monthlyExpenses,
        analytics,
        refreshExpenses: fetchExpenses,
        refreshAnalytics: fetchAnalytics,
      }}
    >
      {children}
    </ExpenseContext.Provider>
  );
};

export const useExpenses = () => {
  const ctx = useContext(ExpenseContext);
  if (!ctx) throw new Error("useExpenses must be used within ExpenseProvider");
  return ctx;
};
