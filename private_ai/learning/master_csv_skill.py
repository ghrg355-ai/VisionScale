"""AI-851 candidate: bounded in-memory comma-separated text import."""
import csv
import io


def import_csv_records(source):
    if type(source) is not str or not source or len(source) > 65536 or "\x00" in source:
        raise ValueError("Invalid CSV input")
    reader = csv.reader(io.StringIO(source, newline=""), strict=True)
    try:
        columns = next(reader, [])
        if not 1 <= len(columns) <= 32 or any(not c.strip() or len(c) > 128 for c in columns) or len(set(columns)) != len(columns):
            raise ValueError("Invalid CSV headers")
        rows = []
        for row in reader:
            if len(rows) >= 100 or len(row) != len(columns) or any(len(v) > 4096 for v in row):
                raise ValueError("Invalid CSV row")
            rows.append(dict(zip(columns, row)))
    except csv.Error as exc:
        raise ValueError("Malformed CSV") from exc
    return {"columns": columns, "rows": rows, "row_count": len(rows)}
