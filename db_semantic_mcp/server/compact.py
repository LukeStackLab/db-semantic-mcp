"""Transport-layer response shaping helper."""

from typing import Any

NULLABLE_FALSE_KEEP: frozenset[str] = frozenset(
    {
        "is_nullable",
        "allowed",
        "executed",
        "found",
        "truncated",
        "readonly",
        "exceeded_cap",
        "metadata_complete",
        "ambiguous",
        "result_complete",
        "columns_omitted",
        "stale",
        "refreshing",
        "refresh_failed",
        "hit",
        "definition_withheld",
        "dependencies_omitted",
        "nullable",
        "optional",
        "automatic_retry_allowed",
        "selection_required",
        # Explicit denials. Omitting false here makes a restricted policy look open.
        "select",
        "insert",
        "update",
        "delete",
        "truncate",
        "create",
        "alter",
        "drop",
        "execute",
        "merge",
        "require_where_for_update",
        "require_where_for_delete",
        "require_top_for_select",
        "allow_multi_statement",
        "remote_sources",
        "definitions",
        "dependencies",
        "remote_column_defaults",
        "native_timestamp_timezone",
    }
)

NULL_KEEP = frozenset({"total_row_count"})
EMPTY_KEEP = frozenset({"rows", "sample_rows", "candidates", "column_pairs", "data", "databases"})


def _is_falsy_strippable(value: Any) -> bool:
    return value is None or value == [] or value == {} or value is False


def _merge_table_id(d: dict) -> dict:
    schema = d.get("schema_name")
    table = d.get("table_name")
    if not (isinstance(schema, str) and isinstance(table, str) and schema and table):
        return d
    out: dict[str, Any] = {}
    merged = False
    for k, v in d.items():
        if k == "schema_name":
            if not merged:
                out["table"] = f"{schema}.{table}"
                merged = True
        elif k == "table_name":
            continue
        else:
            out[k] = v
    return out


def _merge_object_id(d: dict) -> dict:
    schema = d.get("schema")
    name = d.get("object_name")
    if not (isinstance(schema, str) and isinstance(name, str) and schema and name):
        return d
    out: dict[str, Any] = {}
    merged = False
    for k, v in d.items():
        if k == "schema":
            if not merged:
                out["object"] = f"{schema}.{name}"
                merged = True
        elif k == "object_name":
            continue
        elif k == "object_type":
            out["type"] = v
        else:
            out[k] = v
    return out


def compact(obj: Any) -> Any:
    """Recursively strip falsy values and merge identifier pairs.

    Application order within a dict: R2 (table merge) -> R3 (object merge) -> R1 (strip).
    """
    if isinstance(obj, dict):
        merged = _merge_table_id(obj)
        merged = _merge_object_id(merged)
        out: dict[str, Any] = {}
        for k, v in merged.items():
            v = compact(v)
            if (k in NULL_KEEP and v is None) or (k in EMPTY_KEEP and v in ([], {})):
                out[k] = v
                continue
            if k in NULLABLE_FALSE_KEEP and v is False:
                out[k] = v
                continue
            if _is_falsy_strippable(v):
                continue
            out[k] = v
        return out
    if isinstance(obj, list):
        return [compact(x) for x in obj]
    return obj
