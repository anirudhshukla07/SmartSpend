"""
Migration: Create Anomaly model for anomaly detection
Date: 2024
Description: Creates anomalies table with expense_id, anomaly_type, severity, reason, is_dismissed, is_acknowledged
"""

from sqlalchemy import text
from app.database import engine


def upgrade():
    """Apply the migration"""
    with engine.connect() as conn:
        # Create anomalies table
        conn.execute(text("""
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
        """))
        
        # Add indexes for better query performance
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_anomalies_expense_id ON anomalies(expense_id);
        """))
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_anomalies_severity ON anomalies(severity);
        """))
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_anomalies_is_dismissed ON anomalies(is_dismissed);
        """))
        
        # Add composite index for common query patterns (filtering by dismissed status)
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_anomalies_dismissed_severity 
            ON anomalies(is_dismissed, severity);
        """))
        
        conn.commit()
        print("Migration 003_create_anomaly_model applied successfully")


def downgrade():
    """Rollback the migration"""
    with engine.connect() as conn:
        # Drop indexes
        conn.execute(text("""
            DROP INDEX IF EXISTS idx_anomalies_dismissed_severity;
        """))
        
        conn.execute(text("""
            DROP INDEX IF EXISTS idx_anomalies_is_dismissed;
        """))
        
        conn.execute(text("""
            DROP INDEX IF EXISTS idx_anomalies_severity;
        """))
        
        conn.execute(text("""
            DROP INDEX IF EXISTS idx_anomalies_expense_id;
        """))
        
        # Drop the table
        conn.execute(text("""
            DROP TABLE IF EXISTS anomalies CASCADE;
        """))
        
        conn.commit()
        print("Migration 003_create_anomaly_model rolled back successfully")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "downgrade":
        downgrade()
    else:
        upgrade()
