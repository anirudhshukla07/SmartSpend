-- Migration: Add last_activity column to user_sessions table
-- Purpose: Track session activity for implementing 7-day inactivity expiry
-- Requirements: 13.5, 13.6

-- Add last_activity column with default to current timestamp
ALTER TABLE user_sessions 
ADD COLUMN last_activity TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP;

-- Update existing sessions to set last_activity to created_at
UPDATE user_sessions 
SET last_activity = created_at 
WHERE last_activity IS NULL;

-- Make last_activity NOT NULL after setting defaults
ALTER TABLE user_sessions 
ALTER COLUMN last_activity SET NOT NULL;

-- Create index on last_activity for efficient expiry checks
CREATE INDEX idx_user_sessions_last_activity ON user_sessions(last_activity);
