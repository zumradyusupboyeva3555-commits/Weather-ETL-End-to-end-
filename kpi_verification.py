
import csv
import sys
from datetime import datetime
from pathlib import Path

import pyodbc
from config import CONN_STR          

BASE_DIR = Path(__file__).parent
SQL_FILE = BASE_DIR  / "kpi_queries.sql"
CSV_FILE = BASE_DIR / "logs" / "kpi_results.csv"

TOLERANCE = 0.01   # float hisoblashdagi mayda farqlar uchun


def fetch_values():
    """SQL natijasini {kpi_nomi: {'computed': x, 'expected': y}} ko'rinishiga keltiradi."""
    query = SQL_FILE.read_text(encoding="utf-8")
    with pyodbc.connect(CONN_STR) as conn:
        cur = conn.cursor()
        cur.execute(query)
        print("Ustunlar:", [c[0] for c in cur.description])   # tekshiruv uchun
        rows = cur.fetchall()

    result = {}
    for row in rows:
        kpi_name, source, value = row[0], row[1], row[2]
        result.setdefault(kpi_name, {})[source] = value
    return result


def compare(computed, expected):
    """Ikkalasi teng bo'lsa PASS. Qiymat yo'q (None) bo'lsa FAIL."""
    if computed is None or expected is None:
        return "FAIL"
    return "PASS" if abs(computed - expected) <= TOLERANCE else "FAIL"


def fmt(value):
    return f"{value:.2f}" if value is not None else "N/A"


def main():
    kpis = fetch_values()
    run_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report = []

    for name, vals in kpis.items():
        computed = vals.get("computed")
        expected = vals.get("expected")
        report.append({
            "run_at": run_at,
            "kpi": name,
            "computed": fmt(computed),
            "expected": fmt(expected),
            "status": compare(computed, expected),
        })

    # 1) Jadval ko'rinishida chiqarish
    print(f"{'KPI':<24}{'Computed':>12}{'Expected':>12}  Natija")
    print("-" * 56)
    for r in report:
        print(f"{r['kpi']:<24}{r['computed']:>12}{r['expected']:>12}  {r['status']}")

    overall = "PASS" if all(r["status"] == "PASS" for r in report) else "FAIL"
    print("-" * 56)
    print(f"UMUMIY NATIJA: {overall}")

    # 2) CSV ga yozish
    CSV_FILE.parent.mkdir(exist_ok=True)
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=report[0].keys())
        writer.writeheader()
        writer.writerows(report)
    print(f"CSV saqlandi: {CSV_FILE}")

    # 3) Exit code (automation / CI uchun)
    sys.exit(0 if overall == "PASS" else 1)


if __name__ == "__main__":
    main()


