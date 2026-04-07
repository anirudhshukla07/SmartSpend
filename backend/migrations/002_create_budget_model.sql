-- Migration: Create Budget model for budget management
-- Date: 2024
-- Description: Creates budgets table with user_id, category, monthly_limit, start_date, used_amount

-- Create budgets table
CREATE TABLE IF NOT EXISTS budgets (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    category VARCHAR(100) NOT NULL,
    monthly_limit NUMERIC(10, 2) NOT NULL,
    start_date DATE NOT NULL,
    used_amount NUMERIC(10, 2) NOT NULL DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_budgets_user_id 
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Add indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_budgets_user_id ON budgets(user_id);
CREATE INDEX IF NOT EXISTS idx_budgets_category ON budgets(category);

-- Add composite index for user_id and category (common query pattern)
CREATE INDEX IF NOT EXISTS idx_budgets_user_category ON budgets(user_id, category);

-- Comments for documentation
COMMENT ON TABLE budgets IS 'User budget definitions for expense categories';
COMMENT ON COLUMN budgets.user_id IS 'Foreign key to users table';
COMMENT ON COLUMN budgets.category IS 'Budget category (Food, Transport, Shopping, Entertainment, Bills, Healthcare, Education, Other)';
COMMENT ON COLUMN budgets.monthly_limit IS 'Maximum spending limit for the category per month';
COMMENT ON COLUMN budgets.start_date IS 'Date when the budget period starts';
COMMENT ON COLUMN budgets.used_amount IS 'Current amount spent against this budget';
COMMENT ON COLUMN budgets.created_at IS 'Timestamp when budget was created';
COMMENT ON COLUMN budgets.updated_at IS 'Timestamp when budget was last updated';
