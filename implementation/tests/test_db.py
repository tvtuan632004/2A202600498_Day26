import pytest

from db import SQLiteAdapter, ValidationError
from init_db import create_database


@pytest.fixture()
def adapter(tmp_path):
    db_path = create_database(tmp_path / "school.sqlite3")
    return SQLiteAdapter(db_path)


def test_search_filters_ordering_and_pagination(adapter):
    result = adapter.search(
        "students",
        filters={"cohort": "A1"},
        columns=["name", "cohort"],
        order_by="name",
        limit=1,
        offset=0,
    )

    assert result["count"] == 1
    assert result["max_limit"] == 100
    assert result["next_offset"] == 1
    assert result["rows"][0] == {"name": "An Nguyen", "cohort": "A1"}


def test_insert_returns_payload_with_id(adapter):
    result = adapter.insert(
        "students",
        {"name": "Hoa Vu", "cohort": "A1", "email": "hoa.vu@example.com"},
    )

    assert result["table"] == "students"
    assert result["inserted"]["id"] > 0
    assert result["inserted"]["name"] == "Hoa Vu"


def test_aggregate_avg_by_group(adapter):
    result = adapter.aggregate("enrollments", "avg", column="score", group_by="status")

    rows = {row["group_key"]: row["value"] for row in result["rows"]}
    assert "active" in rows
    assert "completed" in rows


def test_count_all_rows(adapter):
    result = adapter.aggregate("students", "count")

    assert result["rows"] == [{"value": 4}]


def test_rejects_unknown_table(adapter):
    with pytest.raises(ValidationError, match="unknown table"):
        adapter.search("missing_table")


def test_rejects_unknown_column(adapter):
    with pytest.raises(ValidationError, match="unknown column"):
        adapter.search("students", columns=["password"])


def test_rejects_unsupported_operator(adapter):
    with pytest.raises(ValidationError, match="unsupported filter operator"):
        adapter.search("students", filters={"column": "name", "operator": "regex", "value": "A.*"})


def test_rejects_bad_aggregate(adapter):
    with pytest.raises(ValidationError, match="requires a column"):
        adapter.aggregate("enrollments", "avg")


def test_rejects_empty_insert(adapter):
    with pytest.raises(ValidationError, match="non-empty object"):
        adapter.insert("students", {})
