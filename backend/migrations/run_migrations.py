"""
Migration runner script for SmartSpend database migrations
Usage: python run_migrations.py [upgrade|downgrade] [migration_number]
"""

import sys
import os

# Add parent directory to path to import app modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.database import engine, Base
from app.models import User, Expense, UserSession, Budget, Anomaly


def create_tables():
    """Create all tables if they don't exist"""
    print("Creating tables if they don't exist...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully")


def run_migration(migration_name, action="upgrade"):
    """Run a specific migration"""
    try:
        migration_module = __import__(migration_name)
        
        if action == "upgrade":
            migration_module.upgrade()
        elif action == "downgrade":
            migration_module.downgrade()
        else:
            print(f"Unknown action: {action}")
            sys.exit(1)
            
    except ImportError as e:
        print(f"Migration {migration_name} not found: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error running migration: {e}")
        sys.exit(1)


# Migration mapping
MIGRATIONS = {
    "001": "001_extend_expense_model",
    "002": "002_create_budget_model",
    "003": "003_create_anomaly_model",
    "004": "004_update_user_model_security",
    "005": "005_add_session_last_activity",
}


def main():
    """Main migration runner"""
    if len(sys.argv) < 2:
        print("Usage: python run_migrations.py [init|upgrade|downgrade] [migration_number]")
        print("\nExamples:")
        print("  python run_migrations.py init                    # Create all tables")
        print("  python run_migrations.py upgrade 001             # Run migration 001")
        print("  python run_migrations.py downgrade 001           # Rollback migration 001")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "init":
        create_tables()
    elif command in ["upgrade", "downgrade"]:
        if len(sys.argv) < 3:
            print(f"Please specify migration number for {command}")
            sys.exit(1)
        
        migration_number = sys.argv[2]
        
        if migration_number not in MIGRATIONS:
            print(f"Unknown migration number: {migration_number}")
            print(f"Available migrations: {', '.join(MIGRATIONS.keys())}")
            sys.exit(1)
        
        migration_name = MIGRATIONS[migration_number]
        
        print(f"Running {command} for migration {migration_name}...")
        run_migration(migration_name, command)
    else:
        print(f"Unknown command: {command}")
        print("Available commands: init, upgrade, downgrade")
        sys.exit(1)


if __name__ == "__main__":
    main()
