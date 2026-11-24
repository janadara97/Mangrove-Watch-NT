-- Read-only login for the web API: it can read results, never change anything.
-- Run once. The password comes from .env (see the command below), not from this file.
--
-- docker exec -i mangrove-watch-nt-postgis-1 psql -U pipeline -d mangrove -v ON_ERROR_STOP=1 \
--   -v api_password="$(grep '^API_DB_PASSWORD=' .env | cut -d= -f2-)" < db/postgis/007_api_role.sql

-- 1. The login
CREATE ROLE api LOGIN PASSWORD :'api_password';

-- 2. Allow it to connect, and to read the results schema only
GRANT CONNECT ON DATABASE mangrove TO api;
GRANT USAGE ON SCHEMA results TO api;
GRANT SELECT ON ALL TABLES IN SCHEMA results TO api;

-- 3. Tables and views made later in results can be read too
ALTER DEFAULT PRIVILEGES IN SCHEMA results GRANT SELECT ON TABLES TO api;
