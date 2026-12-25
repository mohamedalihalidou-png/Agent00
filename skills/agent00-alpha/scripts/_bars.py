"""Read and write the Agent00 bar file. Each skill carries its own copy so it works when installed alone."""
import csv


def read(path, start=None, end=None):
    """Rows as dicts: date stays text, every other column becomes a float, or None when blank."""
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            d = r["date"]
            if (start and d < start) or (end and d[:len(end)] > end):
                continue
            for k in list(r):
                if k != "date":
                    try:
                        r[k] = float(r[k])
                    except (TypeError, ValueError):
                        r[k] = None
            rows.append(r)
    return rows


def write(path, rows, fields):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(fields)
        for r in rows:
            w.writerow(["" if r.get(k) is None else r[k] for k in fields])
