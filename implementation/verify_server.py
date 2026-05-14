from __future__ import annotations

import json
from pathlib import Path

from db import SQLiteAdapter, ValidationError
from init_db import DB_PATH, create_database


def main() -> None:
    db_path = create_database(DB_PATH)
    adapter = SQLiteAdapter(db_path)

    checks = {
        "database": str(Path(db_path).resolve()),
        "tables": adapter.list_tables(),
        "schema_students": adapter.get_table_schema("students"),
        "search_a1": adapter.search(
            "students",
            filters={"cohort": "A1"},
            columns=["id", "name", "cohort"],
            order_by="name",
        ),
        "insert_student": adapter.insert(
            "students",
            {
                "name": "Hoa Vu",
                "cohort": "A1",
                "email": "hoa.vu@example.com",
            },
        ),
        "count_students": adapter.aggregate("students", "count"),
        "avg_score_by_status": adapter.aggregate("enrollments", "avg", column="score", group_by="status"),
    }

    try:
        adapter.search("missing_table")
    except ValidationError as exc:
        checks["invalid_search"] = {"ok": False, "message": str(exc)}

    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
