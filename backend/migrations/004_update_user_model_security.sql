-- Migration: Update User model for enhanced security
-- Date: 2024
-- Description: Adds last_login timestamp field to users table

-- Add last_login column
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login TIMESTAMP WITH TIME ZONE;

-- Note: password_hash column already exists
-- The auth module will be updated to use bcrypt with cost factor 12
-- Existing password hashes will need to be regenerated on next user login
