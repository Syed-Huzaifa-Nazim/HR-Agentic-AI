from __future__ import annotations

from sqlalchemy import JSON, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.types import TypeDecorator

# Cross-dialect JSONB (PostgreSQL) / JSON (SQLite)
JSONBType = JSON().with_variant(JSONB(), "postgresql")


class StringArrayType(TypeDecorator):
    """Stores list[str] as PostgreSQL TEXT[] and SQLite JSON list."""

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(ARRAY(Text))
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value, dialect):
        if value is None:
            return []
        return list(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return []
        return list(value)
