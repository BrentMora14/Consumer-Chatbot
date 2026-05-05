"""
src/database.py
Owns the SQLite connection and all query execution.
"""

import sqlite3
import textwrap

import pandas as pd


class DatabaseManager:
    """Opens a SQLite database and provides schema introspection + safe query execution."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------

    def get_schema(self) -> str:
        """
        Return a human-readable schema string (table + columns + types).
        This is injected into the Claude system prompt so it knows the DB layout.
        """
        cursor = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;"
        )
        tables = [row[0] for row in cursor.fetchall()]

        parts = []
        for table in tables:
            col_cursor = self.conn.execute(f"PRAGMA table_info({table});")
            cols = col_cursor.fetchall()
            col_defs = ", ".join(
                f"{col[1]} {col[2]}" for col in cols
            )
            # Also grab a sample row count
            count = self.conn.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0]
            parts.append(
                f"Table: {table} ({count} rows)\n  Columns: {col_defs}"
            )

        return "\n\n".join(parts)

    def get_sample_values(self) -> str:
        """
        Return a small sample of categorical values so Claude can use exact strings.
        e.g. region names, brand names, category names.
        """
        snippets = []

        for col, table in [("brand", "products"), ("category", "products"), ("region", "sales"), ("sentiment", "reviews")]:
            rows = self.conn.execute(
                f"SELECT DISTINCT {col} FROM {table} ORDER BY {col};"
            ).fetchall()
            values = ", ".join(f'"{r[0]}"' for r in rows)
            snippets.append(f"{table}.{col} values: {values}")

        return "\n".join(snippets)

    # ------------------------------------------------------------------
    # Query execution
    # ------------------------------------------------------------------

    def execute(self, sql: str) -> tuple[pd.DataFrame | None, str | None]:
        """
        Execute a SQL string.

        Returns:
            (DataFrame, None)   on SELECT success
            (None, error_msg)   on any failure
        """
        try:
            df = pd.read_sql_query(sql, self.conn)
            return df, None
        except Exception as exc:
            return None, str(exc)

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def close(self) -> None:
        self.conn.close()
