# Database Migrations

This directory contains database migration scripts for the SmartSpend application.

## Migration Files

- `001_extend_expense_model.sql` - SQL migration script (for manual execution)
- `001_extend_expense_model.py` - Python migration script (for programmatic execution)
- `run_migrations.py` - Migration runner utility

## Running Migrations

### Initialize Database (Create Tables)

```bash
cd backend
python migrations/run_migrations.py init
```

This will create all tables defined in the models if they don't exist.

### Apply a Migration (Upgrade)

```bash
cd backend
python migrations/run_migrations.py upgrade 001
```

This will apply migration 001 to add new fields to the Expense model.

### Rollback a Migration (Downgrade)

```bash
cd backend
python migrations/run_migrations.py downgrade 001
```

This will rollback migration 001, removing the new fields from the Expense model.

### Manual SQL Execution

If you prefer to run migrations manually using SQL:

```bash
psql -U postgres -d expense_ai -f migrations/001_extend_expense_model.sql
```

## Migration 001: Extend Expense Model

**Purpose**: Add new fields to support AI Financial Coach features

**New Fields**:
- `user_id` - Foreign key to users table
- `payment_mode` - Payment method (cash, card, UPI, wallet, other)
- `tax_amount` - Tax amount from receipt
- `subtotal` - Subtotal before tax
- `items_json` - JSON string containing line items
- `is_anomalous` - Boolean flag for anomaly detection
- `time_of_day` - Time when expense occurred

**Backward Compatibility**: All new fields are nullable (except `is_anomalous` which defaults to FALSE), ensuring existing records remain valid.

## Migration 002: Create Budget Model

**Purpose**: Create budgets table for budget management system

**Table**: `budgets`

**Fields**:
- `id` - Primary key (auto-increment)
- `user_id` - Foreign key to users table (NOT NULL)
- `category` - Budget category (NOT NULL)
- `monthly_limit` - Maximum spending limit per month (NOT NULL)
- `start_date` - Budget period start date (NOT NULL)
- `used_amount` - Current amount spent (NOT NULL, default 0.0)
- `created_at` - Timestamp when budget was created
- `updated_at` - Timestamp when budget was last updated

**Indexes**:
- `idx_budgets_user_id` - Index on user_id for efficient user queries
- `idx_budgets_category` - Index on category for category-based queries
- `idx_budgets_user_category` - Composite index on (user_id, category) for common query patterns

**Foreign Keys**:
- `user_id` references `users(id)` with CASCADE delete

**Supported Categories**: Food, Transport, Shopping, Entertainment, Bills, Healthcare, Education, Other

## Creating New Migrations

1. Create a new migration file with the next number: `002_migration_name.py`
2. Implement `upgrade()` and `downgrade()` functions
3. Update `run_migrations.py` if needed to support the new migration
4. Document the migration in this README

## Best Practices

- Always test migrations on a development database first
- Create both upgrade and downgrade functions
- Make migrations backward compatible when possible
- Use transactions to ensure atomicity
- Document all schema changes
