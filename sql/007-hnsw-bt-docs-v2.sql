-- El HNSW parcial de bt_docs_v2, la documentación Bantotal V2.x de docs/CAP_BT (2026-12-11).
--
--   psql -U gxrag -d gxrag -h 127.0.0.1 -p 5433 -f sql/007-hnsw-bt-docs-v2.sql
--
-- Cada colección de KNOWN_COLLECTIONS (src/collection_policy.py) necesita su propio índice: el porqué está en
-- sql/006-hnsw-per-collection.sql, y tests/test_hnsw_per_collection.py falla si falta. Sin CONCURRENTLY por la
-- misma razón que el 006 (conftest aplica los sql/0*.sql en una transacción). Con la colección vacía el build es
-- inmediato; no correrlo con una ingesta en curso.

\set ON_ERROR_STOP on

CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw_bt_docs_v2
    ON chunks USING hnsw (embedding vector_cosine_ops) WHERE collection = 'bt_docs_v2';
