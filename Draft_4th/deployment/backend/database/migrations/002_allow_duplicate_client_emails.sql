-- ==========================================
-- Allow duplicate client emails
-- Migration: 002_allow_duplicate_client_emails
-- ==========================================

\echo 'Starting migration 002_allow_duplicate_client_emails...'

BEGIN;

SET search_path TO communilab, public;

DO $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM pg_constraint
    WHERE conname = 'clients_email_key'
      AND conrelid = 'clients'::regclass
  ) THEN
    ALTER TABLE clients DROP CONSTRAINT clients_email_key;
  END IF;
  IF EXISTS (
    SELECT 1
    FROM pg_constraint
    WHERE conname = 'uq_clients_email'
      AND conrelid = 'clients'::regclass
  ) THEN
    ALTER TABLE clients DROP CONSTRAINT uq_clients_email;
  END IF;
END;
$$;

INSERT INTO schema_migrations (version, description)
VALUES ('002', 'Allow duplicate emails in clients table')
ON CONFLICT (version) DO NOTHING;

COMMIT;

\echo 'Migration 002_allow_duplicate_client_emails completed successfully!'
