-- NOU Hotspot Biller — database bootstrap (system requirements §2.1, §2.2).
-- Runs once on an empty database. Extensions required by the schema:
--   pg_trgm   — partial phone search
--   pgcrypto  — gen_random_uuid(), field-level helpers
--   btree_gin — composite GIN indexes
--   uuid-ossp — legacy UUID helpers (UUID v7 is generated in the application)

CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS btree_gin;

-- Database roles. The application connects as the owner and switches role per
-- transaction; the tenant role has no rights outside its own schema.
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'nou_app_tenant') THEN
    CREATE ROLE nou_app_tenant NOLOGIN;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'nou_app_platform') THEN
    CREATE ROLE nou_app_platform NOLOGIN;
  END IF;
END
$$;

-- The bootstrap user is the superuser in local development.
DO $$
BEGIN
  EXECUTE format('GRANT nou_app_tenant TO %I', current_user);
  EXECUTE format('GRANT nou_app_platform TO %I', current_user);
END
$$;

-- Shared schemas. Tenant schemas are created by the provisioning service
-- (Chapter 4 §4.1) and are never created by a migration.
CREATE SCHEMA IF NOT EXISTS public;
CREATE SCHEMA IF NOT EXISTS platform;

GRANT USAGE ON SCHEMA public TO nou_app_tenant, nou_app_platform;
GRANT USAGE ON SCHEMA platform TO nou_app_platform;

-- Tenant sessions may read only the filtered views exposed in public.
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT ON TABLES TO nou_app_tenant;

ALTER DEFAULT PRIVILEGES IN SCHEMA platform
  REVOKE ALL ON TABLES FROM nou_app_tenant;

-- A statement timeout protects the platform from unbounded queries.
ALTER DATABASE nou_biller SET statement_timeout = '30s';
