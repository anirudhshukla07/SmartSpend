"""
Migration: Extend Expense model with new fields for AI Financial Coach
Date: 2024
Description: Adds user_id, payment_mode, tax_amount, subtotal, items_json, is_anomalous, and time_of_day fields
"""

from sqlalchemy import text
from app.database import engine


def upgrade():
    """Apply the migration"""
    with engine.connect() as conn:
        # Add new columns to expenses table
        conn.execute(text("""
            ALTER TABLE expenses ADD COLUMN IF NOT EXISTS user_id INTEGER;
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses ADD COLUMN IF NOT EXISTS payment_mode VARCHAR(50);
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses ADD COLUMN IF NOT EXISTS tax_amount NUMERIC(10, 2);
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses ADD COLUMN IF NOT EXISTS subtotal NUMERIC(10, 2);
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses ADD COLUMN IF NOT EXISTS items_json TEXT;
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses ADD COLUMN IF NOT EXISTS is_anomalous BOOLEAN DEFAULT FALSE;
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses ADD COLUMN IF NOT EXISTS time_of_day TIME;
        """))
        
        # Update existing records to set is_anomalous to false if NULL
        conn.execute(text("""
            UPDATE expenses SET is_anomalous = FALSE WHERE is_anomalous IS NULL;
        """))
        
        # Add foreign key constraint for user_id (if not exists)
        # Note: PostgreSQL doesn't have IF NOT EXISTS for constraints, so we try-catch
        try:
            conn.execute(text("""
                ALTER TABLE expenses ADD CONSTRAINT fk_expenses_user_id 
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
            """))
        except Exception as e:
            print(f"Foreign key constraint may already exist: {e}")
        
        # Add index on user_id for better query performance
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_expenses_user_id ON expenses(user_id);
        """))
        
        conn.commit()
        print("Migration 001_extend_expense_model applied successfully")


def downgrade():
    """Rollback the migration"""
    with engine.connect() as conn:
        # Drop the index
        conn.execute(text("""
            DROP INDEX IF EXISTS idx_expenses_user_id;
        """))
        
        # Drop the foreign key constraint
        try:
            conn.execute(text("""
                ALTER TABLE expenses DROP CONSTRAINT IF EXISTS fk_expenses_user_id;
            """))
        except Exception as e:
            print(f"Error dropping foreign key constraint: {e}")
        
        # Drop the columns
        conn.execute(text("""
            ALTER TABLE expenses DROP COLUMN IF EXISTS time_of_day;
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses DROP COLUMN IF EXISTS is_anomalous;
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses DROP COLUMN IF EXISTS items_json;
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses DROP COLUMN IF EXISTS subtotal;
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses DROP COLUMN IF EXISTS tax_amount;
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses DROP COLUMN IF EXISTS payment_mode;
        """))
        
        conn.execute(text("""
            ALTER TABLE expenses DROP COLUMN IF EXISTS user_id;
        """))
        
        conn.commit()
        print("Migration 001_extend_expense_model rolled back successfully")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "downgrade":
        downgrade()
    else:
        upgrade()
