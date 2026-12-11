"""Lightweight, non-destructive schema migrations.

The project historically created tables with ``Base.metadata.create_all``.
This module adds newly introduced columns to existing databases without
dropping data. It works for SQLite (development) and PostgreSQL (production).

For large schema changes, Alembic should replace this module, but the
additive migrations here keep existing deployments usable.
"""
import logging
from sqlalchemy import inspect, text
from app.core.database import engine

logger = logging.getLogger("specwise.migrations")

# table -> [(column, DDL type, default for existing rows)]
ADDITIVE_COLUMNS = {
    "documents": [
        ("version", "INTEGER", "1"),
    ],
    "requirements": [
        ("session_id", "INTEGER", None),
        ("page_number", "INTEGER", None),
        ("analysis_method", "VARCHAR(20)", "'rule'"),
        ("quality_score", "FLOAT", "0"),
        ("clarity_score", "FLOAT", "0"),
        ("completeness_score", "FLOAT", "0"),
        ("testability_score", "FLOAT", "0"),
        ("consistency_score", "FLOAT", "0"),
        ("traceability_score", "FLOAT", "0"),
        ("measurability_score", "FLOAT", "0"),
        ("quality_issues", "JSON", None),
    ],
    "findings": [
        ("subtype", "VARCHAR(50)", None),
        ("priority", "VARCHAR(10)", "'p3'"),
        ("confidence", "FLOAT", "0.7"),
        ("analysis_method", "VARCHAR(20)", "'rule'"),
        ("status", "VARCHAR(20)", "'open'"),
        ("resolution_reason", "TEXT", None),
        ("reviewed_at", "TIMESTAMP", None),
    ],
    "risks": [
        ("priority", "VARCHAR(10)", "'p3'"),
        ("resolution_status", "VARCHAR(20)", "'open'"),
    ],
    "analysis_sessions": [
        ("conflicts_found", "INTEGER", "0"),
        ("dependencies_found", "INTEGER", "0"),
        ("duplicates_found", "INTEGER", "0"),
        ("avg_quality_score", "FLOAT", "0"),
        ("analysis_method", "VARCHAR(20)", "'rule'"),
        ("snapshot", "JSON", None),
    ],
}


def run_migrations() -> None:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    is_sqlite = engine.dialect.name == "sqlite"

    with engine.begin() as conn:
        for table, columns in ADDITIVE_COLUMNS.items():
            if table not in existing_tables:
                continue
            current = {c["name"] for c in inspector.get_columns(table)}
            for name, ddl_type, default in columns:
                if name in current:
                    continue
                col_type = "TEXT" if (is_sqlite and ddl_type == "JSON") else ddl_type
                ddl = f"ALTER TABLE {table} ADD COLUMN {name} {col_type}"
                if default is not None:
                    ddl += f" DEFAULT {default}"
                try:
                    conn.execute(text(ddl))
                    logger.info("Added column %s.%s", table, name)
                except Exception as exc:  # pragma: no cover - dialect specific
                    logger.warning("Could not add column %s.%s: %s", table, name, exc)
