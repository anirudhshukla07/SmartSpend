"""
Migration: Update User model for enhanced security
Date: 2024
Description: Adds last_login timestamp field to users table for authentication logging
Note: password_hash already exists and will be updated to use bcrypt in the auth module
"""

from sqlalchemy import text
from app.database import engine


def upgrade():
    """Apply the migration"""
    with engine.connect() as conn:
        # Add last_login column to users table
        conn.execute(text("""
            ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login TIMESTAMP WITH TIME ZONE;
        """))
        
        conn.commit()
        print("Migration 004_update_user_model_security applied successfully")


def downgrade():
    """Rollback the migration"""
    with engine.connect() as conn:
        # Drop the last_login column
        conn.execute(text("""
            ALTER TABLE users DROP COLUMN IF EXISTS last_login;
        """))
        
        conn.commit()
        print("Migration 004_update_user_model_security rolled back successfully")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "downgrade":
        downgrade()
    else:
        upgrade()
