"""
Migration: Add authentication logging table
Date: 2024
Description: Creates auth_logs table to track all authentication attempts
Requirements: 13.7
"""

from sqlalchemy import create_engine, Column, Integer, String, Boolean, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base
import os

Base = declarative_base()

class AuthLog(Base):
    __tablename__ = "auth_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    email = Column(String(150), nullable=False, index=True)
    action = Column(String(50), nullable=False)  # login, signup, logout
    success = Column(Boolean, nullable=False)
    ip_address = Column(String(45), nullable=True)  # IPv6 max length is 45
    user_agent = Column(Text, nullable=True)
    failure_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

def upgrade():
    """Create auth_logs table"""
    db_url = os.getenv("DATABASE_URL", "sqlite:///./smartspend.db")
    engine = create_engine(db_url)
    
    # Create the auth_logs table using raw SQL to avoid foreign key issues
    from sqlalchemy import text
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS auth_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                email VARCHAR(150) NOT NULL,
                action VARCHAR(50) NOT NULL,
                success BOOLEAN NOT NULL,
                ip_address VARCHAR(45),
                user_agent TEXT,
                failure_reason TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_auth_logs_user_id ON auth_logs(user_id)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_auth_logs_email ON auth_logs(email)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_auth_logs_created_at ON auth_logs(created_at)"))
        conn.commit()
    print("✓ Created auth_logs table")

def downgrade():
    """Drop auth_logs table"""
    db_url = os.getenv("DATABASE_URL", "sqlite:///./smartspend.db")
    engine = create_engine(db_url)
    
    # Drop the auth_logs table
    from sqlalchemy import text
    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS auth_logs"))
        conn.commit()
    print("✓ Dropped auth_logs table")

if __name__ == "__main__":
    upgrade()
