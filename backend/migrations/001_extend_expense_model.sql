-- Migration: Extend Expense model with new fields for AI Financial Coach
-- Date: 2024
-- Description: Adds user_id, payment_mode, tax_amount, subtotal, items_json, is_anomalous, and time_of_day fields

-- Add new columns to expenses table
ALTER TABLE expenses ADD COLUMN IF NOT EXISTS user_id INTEGER;
ALTER TABLE expenses ADD COLUMN IF NOT EXISTS payment_mode VARCHAR(50);
ALTER TABLE expenses ADD COLUMN IF NOT EXISTS tax_amount NUMERIC(10, 2);
ALTER TABLE expenses ADD COLUMN IF NOT EXISTS subtotal NUMERIC(10, 2);
ALTER TABLE expenses ADD COLUMN IF NOT EXISTS items_json TEXT;
ALTER TABLE expenses ADD COLUMN IF NOT EXISTS is_anomalous BOOLEAN DEFAULT FALSE NOT NULL;
ALTER TABLE expenses ADD COLUMN IF NOT EXISTS time_of_day TIME;

-- Add foreign key constraint for user_id
ALTER TABLE expenses ADD CONSTRAINT fk_expenses_user_id 
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;

-- Add index on user_id for better query performance
CREATE INDEX IF NOT EXISTS idx_expenses_user_id ON expenses(user_id);

-- Update existing records to set is_anomalous to false if NULL
UPDATE expenses SET is_anomalous = FALSE WHERE is_anomalous IS NULL;

-- Comments for documentation
COMMENT ON COLUMN expenses.user_id IS 'Foreign key to users table';
COMMENT ON COLUMN expenses.payment_mode IS 'Payment method: cash, card, UPI, wallet, other';
COMMENT ON COLUMN expenses.tax_amount IS 'Tax amount extracted from receipt';
COMMENT ON COLUMN expenses.subtotal IS 'Subtotal before tax';
COMMENT ON COLUMN expenses.items_json IS 'JSON string containing line items from receipt';
COMMENT ON COLUMN expenses.is_anomalous IS 'Flag indicating if expense is detected as anomalous';
COMMENT ON COLUMN expenses.time_of_day IS 'Time of day when expense occurred';
