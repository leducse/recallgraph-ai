#!/usr/bin/env bash
set -euo pipefail

docker compose up -d postgres
docker compose exec -T postgres pg_isready -U recallgraph -d recallgraph
docker compose exec -T postgres psql -U recallgraph -d recallgraph -c "select extname from pg_extension where extname = 'vector'"
docker compose exec -T postgres psql -U recallgraph -d recallgraph -c "select table_name from information_schema.tables where table_schema = 'public' order by table_name"
docker compose exec -T postgres psql -U recallgraph -d recallgraph -c "select attname, atttypid::regtype::text as type from pg_attribute where attrelid = 'evidence_chunks'::regclass and attname in ('embedding', 'text_search') order by attname"
docker compose exec -T postgres psql -U recallgraph -d recallgraph -c "select indexname from pg_indexes where schemaname = 'public' order by indexname"

