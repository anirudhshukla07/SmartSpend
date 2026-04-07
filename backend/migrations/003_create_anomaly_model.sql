-- Migration: Create Anomaly model for anomaly detection
-- Date: 2024
-- Description: Creates anomalies table with expense_id, anomaly_type, severity, reason, is_dismissed, is_acknowledged

-- Create anomalies table
CREATE TABLE IF NOT EXISTS anomalies (
    id SERIAL PRIMARY KEY,
    expense_id INTEGER NOT NULL,
    anomaly_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    reason TEXT NOT NULL,
    is_dismissed BOOLEAN NOT NULL DEFAULT FALSE,
    is_acknowledged BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_anomalies_expense_id 
        FOREIGN KEY (expense_id) REFERENCES expenses(id) ON DELETE CASCADE
);

-- Add indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_anomalies_expense_id ON anomalies(expense_id);
CREATE INDEX IF NOT EXISTS idx_anomalies_severity ON anomalies(severity);
CREATE INDEX IF NOT EXISTS idx_anomalies_is_dismissed ON anomalies(is_dismissed);

-- Add composite index for common query patterns (filtering by dismissed status)
CREATE INDEX IF NOT EXISTS idx_anomalies_dismissed_severity 
ON anomalies(is_dismissed, severity);
