import re

from .schema_types import COLUMN_TYPES


def _require(op, *keys):
    for key in keys:
        if key not in op:
            raise ValueError(f"Operation {op.get('operation')!r} requires {key!r}")


def _text(value):
    return "" if value is None else str(value)


def op_rename(records, op):
    _require(op, "from", "to")
    for record in records:
        if op["from"] in record:
            record[op["to"]] = record.pop(op["from"])
    return records


def op_drop(records, op):
    _require(op, "columns")
    for record in records:
        for column in op["columns"]:
            record.pop(column, None)
    return records


def op_select(records, op):
    _require(op, "columns")
    return [{column: record.get(column) for column in op["columns"]} for record in records]


def op_add(records, op):
    _require(op, "column", "value")
    for record in records:
        record[op["column"]] = op["value"]
    return records


def op_strip(records, op):
    columns = op.get("columns")
    for record in records:
        targets = columns or list(record)
        for column in targets:
            value = record.get(column)
            if isinstance(value, str):
                record[column] = value.strip()
    return records


def op_case(records, op, upper=True):
    _require(op, "columns")
    for record in records:
        for column in op["columns"]:
            value = record.get(column)
            if isinstance(value, str):
                record[column] = value.upper() if upper else value.lower()
    return records


def op_replace(records, op):
    _require(op, "columns", "pattern")
    pattern = re.compile(op["pattern"])
    replacement = op.get("replacement", "")
    for record in records:
        for column in op["columns"]:
            value = record.get(column)
            if isinstance(value, str):
                record[column] = pattern.sub(replacement, value)
    return records


def op_split(records, op):
    _require(op, "column", "targets")
    separator = op.get("separator", ",")
    for record in records:
        value = record.pop(op["column"], None)
        parts = _text(value).split(separator) if value is not None else []
        for index, target in enumerate(op["targets"]):
            record[target] = parts[index].strip() if index < len(parts) else None
    return records


def op_merge(records, op):
    _require(op, "columns", "target")
    separator = op.get("separator", " ")
    for record in records:
        parts = [_text(record.get(column)).strip() for column in op["columns"]]
        record[op["target"]] = separator.join(part for part in parts if part) or None
    return records


def op_map(records, op):
    _require(op, "column", "type")
    type_name = op["type"]
    if type_name not in COLUMN_TYPES:
        raise ValueError(f"Unknown map type: {type_name!r}")
    column = COLUMN_TYPES[type_name](op["column"])
    for record in records:
        record[op["column"]] = column.coerce(record.get(op["column"]))
    return records


COMPARATORS = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "contains": lambda a, b: b in _text(a),
    "regex": lambda a, b: re.search(b, _text(a)) is not None,
    "in": lambda a, b: a in b,
    "not_in": lambda a, b: a not in b,
}


def op_filter(records, op):
    _require(op, "column", "op")
    name = op["op"]
    if name in ("not_null", "is_null"):
        keep_null = name == "is_null"
        return [record for record in records if (record.get(op["column"]) is None) == keep_null]
    if name in ("gt", "lt", "gte", "lte"):
        _require(op, "value")
        threshold = op["value"]
        compare = {
            "gt": lambda v: v > threshold,
            "lt": lambda v: v < threshold,
            "gte": lambda v: v >= threshold,
            "lte": lambda v: v <= threshold,
        }[name]
        kept = []
        for record in records:
            value = record.get(op["column"])
            try:
                numeric = float(value)
                ok = compare(numeric)
            except (TypeError, ValueError):
                ok = compare(_text(value))
            if ok:
                kept.append(record)
        return kept
    if name not in COMPARATORS:
        raise ValueError(f"Unknown filter operator: {name!r}")
    _require(op, "value")
    return [
        record for record in records if COMPARATORS[name](record.get(op["column"]), op["value"])
    ]


def op_dedupe(records, op):
    columns = op.get("columns")
    seen, unique = set(), []
    for record in records:
        keys = columns or list(record)
        signature = tuple(_text(record.get(column)) for column in keys)
        if signature not in seen:
            seen.add(signature)
            unique.append(record)
    return unique


def op_sort(records, op):
    _require(op, "by")
    by = op["by"] if isinstance(op["by"], list) else [op["by"]]
    return sorted(
        records,
        key=lambda record: tuple(_text(record.get(column)).lower() for column in by),
        reverse=bool(op.get("descending", False)),
    )


def op_fill(records, op):
    _require(op, "column", "value")
    for record in records:
        if record.get(op["column"]) in (None, ""):
            record[op["column"]] = op["value"]
    return records


def op_limit(records, op):
    _require(op, "count")
    return records[: int(op["count"])]


def op_validate(records, op):
    _require(op, "required")
    mode = op.get("on_error", "raise")
    valid = []
    for index, record in enumerate(records):
        missing = [column for column in op["required"] if record.get(column) in (None, "")]
        if missing:
            if mode == "raise":
                raise ValueError(f"Row {index} missing required columns: {missing}")
            continue
        valid.append(record)
    return valid


OPERATIONS = {
    "rename": op_rename,
    "drop": op_drop,
    "select": op_select,
    "add": op_add,
    "strip": op_strip,
    "upper": lambda records, op: op_case(records, op, upper=True),
    "lower": lambda records, op: op_case(records, op, upper=False),
    "replace": op_replace,
    "split": op_split,
    "merge": op_merge,
    "map": op_map,
    "filter": op_filter,
    "dedupe": op_dedupe,
    "sort": op_sort,
    "fill": op_fill,
    "limit": op_limit,
    "validate": op_validate,
}


def apply_operations(records, operations):
    result = [dict(record) for record in records]
    for index, operation in enumerate(operations or []):
        name = operation.get("operation")
        if name not in OPERATIONS:
            raise ValueError(f"Unknown operation at index {index}: {name!r}")
        result = OPERATIONS[name](result, operation)
    return result
