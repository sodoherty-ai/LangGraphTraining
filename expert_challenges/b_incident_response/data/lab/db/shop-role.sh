#!/bin/sh
# Runs once, when the lab's database is first made. The shop's services log
# in as "shop", an ordinary role, so when they use up every connection the
# few that Postgres keeps back for its superuser are still free, and the
# lab can still ask the database what is going on.
set -e
psql -v ON_ERROR_STOP=1 -U postgres -d shop -v password="$LAB_DB_PASSWORD" <<'SQL'
create role shop login password :'password';
grant all on schema public to shop;
SQL
