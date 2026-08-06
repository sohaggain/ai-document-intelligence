-- Bootstrap script for local PostgreSQL setup.
-- Run manually if not using the provided docker-compose stack:
--   psql -U postgres -f scripts/init_db.sql

CREATE USER docai_user WITH PASSWORD 'docai_pass';
CREATE DATABASE docai OWNER docai_user;
GRANT ALL PRIVILEGES ON DATABASE docai TO docai_user;

-- Application tables are created automatically on startup in development
-- (see src/main.py) or via Alembic migrations in production.
