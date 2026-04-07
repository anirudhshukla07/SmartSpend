"""
Migration: Add last_activity column to user_sessions table
Purpose: Track session activity for implementing 7-day inactivity expiry
Requirements: 13.5, 13.6
"""

from sqlalchemy import text
from app.database import engine

def upgrade():
    """Add last_activity column to user_sessions table"""
    with engine.connect() as conn:
        # Add last_activity column with default to current timestamp
        conn.execute(text("""
            ALTER TABLE user_sessions 
            ADD COLUMN IF NOT EXISTS last_activity TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
        """))
        
        # Update existing sessions to set last_activity to created_at
        conn.execute(text("""
            UPDATE user_sessions 
            SET last_activity = created_at 
            WHERE last_activity IS NULL
        """))
        
        # Create index on last_activity for efficient expiry checks
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_user_sessions_last_activity 
            ON user_sessions(last_activity)
        """))
        
        conn.commit()
        print("✓ Migration 005: Added last_activity column to user_sessions table")

def downgrade():
    """Remove last_activity column from user_sessions table"""
    with engine.connect() as conn:
        # Drop index
        conn.execute(text("""
            DROP INDEX IF EXISTS idx_user_sessions_last_activity
        """))
        
        # Drop column
        conn.execute(text("""
            ALTER TABLE user_sessions 
            DROP COLUMN IF EXISTS last_activity
        """))
        
        conn.commit()
        print("✓ Migration 005 rollback: Removed last_activity column from user_sessions table")

if __name__ == "__main__":
    print("Running migration 005: Add session last_activity...")
    upgrade()
