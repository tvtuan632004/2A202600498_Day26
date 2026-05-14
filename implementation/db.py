from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any, Protocol


class ValidationError(Exception):
    """Raised when a request cannot be safely executed."""


IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

FILTER_OPERATORS = {
    "eq": "=",
    "ne": "!=",
    "gt": ">",
    "gte": ">=",
    "lt": "<",
    "lte": "<=",
    "like": "LIKE",
    "in": "IN",
}

AGGREGATES = {"count", "avg", "sum", "min", "max"}
MAX_SEARCH_LIMIT = 100


class DatabaseAdapter(Protocol):
    def list_tables(self) -> list[str]:
        ...

    def get_table_schema(self, table: str) -> dict[str, Any]:
        ...

    def get_database_schema(self) -> dict[str, Any]:
        ...

    def search(
        self,
        table: str,
        columns: list[str] | None = None,
        filters: list[dict[str, Any]] | dict[str, Any] | None = None,
        limit: int = 20,
        offset: int = 0,
        order_by: str | None = None,
        descending: bool = False,
    ) -> dict[str, Any]:
        ...

    def insert(self, table: str, values: dict[str, Any]) -> dict[str, Any]:
        ...

    def aggregate(
        self,
        table: str,
        metric: str,
        column: str | None = None,
        filters: list[dict[str, Any]] | dict[str, Any] | None = None,
        group_by: str | None = None,
    ) -> dict[str, Any]:
        ...


class SQLiteAdapter:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def list_tables(self) -> list[str]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            ).fetchall()
        return [row["name"] for row in rows]

    def get_table_schema(self, table: str) -> dict[str, Any]:
        table = self._validate_table(table)
        with self.connect() as conn:
            rows = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
            foreign_keys = conn.execute(f'PRAGMA foreign_key_list("{table}")').fetchall()

        columns = [
            {
                "name": row["name"],
                "type": row["type"],
                "not_null": bool(row["notnull"]),
                "default": row["dflt_value"],
                "primary_key": bool(row["pk"]),
            }
            for row in rows
        ]
        return {
            "table": table,
            "columns": columns,
            "foreign_keys": [dict(row) for row in foreign_keys],
        }

    def get_database_schema(self) -> dict[str, Any]:
        return {
            "database": str(self.db_path),
            "tables": {table: self.get_table_schema(table) for table in self.list_tables()},
        }

    def search(
        self,
        table: str,
        columns: list[str] | None = None,
        filters: list[dict[str, Any]] | dict[str, Any] | None = None,
        limit: int = 20,
        offset: int = 0,
        order_by: str | None = None,
        descending: bool = False,
    ) -> dict[str, Any]:
        table = self._validate_table(table)
        table_columns = self._column_names(table)
        selected_columns = self._validate_columns(columns or table_columns, table_columns)
        limit = self._validate_non_negative_int(limit, "limit", maximum=MAX_SEARCH_LIMIT)
        offset = self._validate_non_negative_int(offset, "offset")

        where_sql, params = self._build_where(table_columns, filters)
        order_sql = ""
        if order_by:
            self._validate_column(order_by, table_columns)
            direction = "DESC" if descending else "ASC"
            order_sql = f' ORDER BY "{order_by}" {direction}'

        column_sql = ", ".join(f'"{column}"' for column in selected_columns)
        sql = f'SELECT {column_sql} FROM "{table}"{where_sql}{order_sql} LIMIT ? OFFSET ?'
        params.extend([limit, offset])

        with self.connect() as conn:
            rows = [dict(row) for row in conn.execute(sql, params).fetchall()]

        return {
            "table": table,
            "columns": selected_columns,
            "count": len(rows),
            "limit": limit,
            "offset": offset,
            "next_offset": offset + len(rows) if len(rows) == limit else None,
            "max_limit": MAX_SEARCH_LIMIT,
            "rows": rows,
        }

    def insert(self, table: str, values: dict[str, Any]) -> dict[str, Any]:
        table = self._validate_table(table)
        if not isinstance(values, dict) or not values:
            raise ValidationError("insert values must be a non-empty object")

        table_columns = self._column_names(table)
        insert_columns = self._validate_columns(list(values.keys()), table_columns)
        column_sql = ", ".join(f'"{column}"' for column in insert_columns)
        placeholders = ", ".join("?" for _ in insert_columns)
        params = [values[column] for column in insert_columns]

        with self.connect() as conn:
            cursor = conn.execute(
                f'INSERT INTO "{table}" ({column_sql}) VALUES ({placeholders})',
                params,
            )
            conn.commit()
            inserted_id = cursor.lastrowid

        payload = dict(values)
        if "id" not in payload:
            payload["id"] = inserted_id
        return {"table": table, "inserted": payload}

    def aggregate(
        self,
        table: str,
        metric: str,
        column: str | None = None,
        filters: list[dict[str, Any]] | dict[str, Any] | None = None,
        group_by: str | None = None,
    ) -> dict[str, Any]:
        table = self._validate_table(table)
        metric = metric.lower()
        if metric not in AGGREGATES:
            raise ValidationError(f"unsupported aggregate metric: {metric}")

        table_columns = self._column_names(table)
        if metric == "count":
            target_sql = "*"
        else:
            if not column:
                raise ValidationError(f"{metric} requires a column")
            self._validate_column(column, table_columns)
            target_sql = f'"{column}"'

        select_parts = []
        if group_by:
            self._validate_column(group_by, table_columns)
            select_parts.append(f'"{group_by}" AS group_key')

        select_parts.append(f'{metric.upper()}({target_sql}) AS value')
        where_sql, params = self._build_where(table_columns, filters)
        group_sql = f' GROUP BY "{group_by}" ORDER BY "{group_by}"' if group_by else ""
        sql = f'SELECT {", ".join(select_parts)} FROM "{table}"{where_sql}{group_sql}'

        with self.connect() as conn:
            rows = [dict(row) for row in conn.execute(sql, params).fetchall()]

        return {
            "table": table,
            "metric": metric,
            "column": column,
            "group_by": group_by,
            "rows": rows,
        }

    def _validate_table(self, table: str) -> str:
        if not isinstance(table, str) or not IDENTIFIER_RE.match(table):
            raise ValidationError(f"invalid table name: {table!r}")
        if table not in self.list_tables():
            raise ValidationError(f"unknown table: {table}")
        return table

    def _column_names(self, table: str) -> list[str]:
        with self.connect() as conn:
            rows = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
        return [row["name"] for row in rows]

    def _validate_columns(self, columns: list[str], table_columns: list[str]) -> list[str]:
        if not columns:
            raise ValidationError("at least one column is required")
        return [self._validate_column(column, table_columns) for column in columns]

    def _validate_column(self, column: str, table_columns: list[str]) -> str:
        if not isinstance(column, str) or not IDENTIFIER_RE.match(column):
            raise ValidationError(f"invalid column name: {column!r}")
        if column not in table_columns:
            raise ValidationError(f"unknown column: {column}")
        return column

    def _build_where(
        self,
        table_columns: list[str],
        filters: list[dict[str, Any]] | dict[str, Any] | None,
    ) -> tuple[str, list[Any]]:
        if not filters:
            return "", []
        normalized_filters = self._normalize_filters(filters)
        clauses: list[str] = []
        params: list[Any] = []

        for item in normalized_filters:
            if not isinstance(item, dict):
                raise ValidationError("each filter must be an object")
            column = self._validate_column(item.get("column"), table_columns)
            operator = item.get("operator", "eq")
            if operator not in FILTER_OPERATORS:
                raise ValidationError(f"unsupported filter operator: {operator}")
            value = item.get("value")

            if operator == "in":
                if not isinstance(value, list) or not value:
                    raise ValidationError("in filters require a non-empty list value")
                placeholders = ", ".join("?" for _ in value)
                clauses.append(f'"{column}" IN ({placeholders})')
                params.extend(value)
            else:
                clauses.append(f'"{column}" {FILTER_OPERATORS[operator]} ?')
                params.append(value)

        return " WHERE " + " AND ".join(clauses), params

    def _normalize_filters(
        self,
        filters: list[dict[str, Any]] | dict[str, Any],
    ) -> list[dict[str, Any]]:
        if isinstance(filters, list):
            return filters
        if {"column", "value"}.issubset(filters.keys()):
            return [filters]
        return [
            {"column": column, "operator": "eq", "value": value}
            for column, value in filters.items()
        ]

    def _validate_non_negative_int(self, value: int, name: str, maximum: int | None = None) -> int:
        if not isinstance(value, int) or value < 0:
            raise ValidationError(f"{name} must be a non-negative integer")
        if maximum is not None and value > maximum:
            raise ValidationError(f"{name} must be <= {maximum}")
        return value
