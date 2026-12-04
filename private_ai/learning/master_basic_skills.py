"""Bounded candidate helpers; no access to files, network or execution gateway."""


def duplicate_passages(passages):
    """AI-455 partial: exact duplicate text only, not semantic similarity."""
    if not isinstance(passages, list) or not 1 <= len(passages) <= 100:
        raise ValueError("Invalid passage count")
    if any(type(p) is not str or not p.strip() or len(p) > 4096 for p in passages):
        raise ValueError("Invalid passage")
    first = {}
    duplicates = []
    for index, passage in enumerate(passages, 1):
        if passage in first:
            duplicates.append({"index": index, "first_index": first[passage]})
        else:
            first[passage] = index
    return duplicates


def inspect_missing_values(columns, rows):
    """AI-852 partial: count absent fields, nulls and blank strings separately."""
    if (not isinstance(columns, list) or not 1 <= len(columns) <= 32
            or any(type(c) is not str or not c.strip() or len(c) > 128 for c in columns)
            or len(set(columns)) != len(columns)):
        raise ValueError("Invalid columns")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        raise ValueError("Invalid row count")
    allowed = set(columns)
    counts = {c: {"absent": 0, "null": 0, "blank": 0} for c in columns}
    for row in rows:
        if type(row) is not dict or not row.keys() <= allowed:
            raise ValueError("Invalid row fields")
        for value in row.values():
            if value is not None and type(value) not in (str, int, bool, float):
                raise ValueError("Invalid cell type")
            if type(value) is str and len(value) > 4096:
                raise ValueError("Cell too long")
            if type(value) is float:
                import math
                if not math.isfinite(value):
                    raise ValueError("Non-finite cell")
        for column in columns:
            if column not in row:
                counts[column]["absent"] += 1
            elif row[column] is None:
                counts[column]["null"] += 1
            elif type(row[column]) is str and not row[column].strip():
                counts[column]["blank"] += 1
    return {"row_count": len(rows), "columns": counts}
