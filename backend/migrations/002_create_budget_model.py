"""
Migration: Create Budget model for budget management
Date: 2024
Description: Creates budgets table with user_id, category, monthly_limit, start_date, used_amount
"""

from sqlalchemy import text
from app.database import engine


def upgrade():
    """Apply the migration"""
    with engine.connect() as conn:
        # Create budgets table
        conn.execute(text("""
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
        """))
        
        # Add indexes for better query performance
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_budgets_user_id ON budgets(user_id);
        """))
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_budgets_category ON budgets(category);
        """))
        
        # Add composite index for user_id and category (common query pattern)
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_budgets_user_category ON budgets(user_id, category);
        """))
        
        conn.commit()
        print("Migration 002_create_budget_model applied successfully")


def downgrade():
    """Rollback the migration"""
    with engine.connect() as conn:
        # Drop indexes
        conn.execute(text("""
            DROP INDEX IF EXISTS idx_budgets_user_category;
        """))
        
        conn.execute(text("""
            DROP INDEX IF EXISTS idx_budgets_category;
        """))
        
        conn.execute(text("""
            DROP INDEX IF EXISTS idx_budgets_user_id;
        """))
        
        # Drop the table
        conn.execute(text("""
            DROP TABLE IF EXISTS budgets CASCADE;
        """))
        
        conn.commit()
        print("Migration 002_create_budget_model rolled back successfully")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "downgrade":
        downgrade()
    else:
        upgrade()
