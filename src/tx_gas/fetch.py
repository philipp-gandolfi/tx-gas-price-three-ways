"""Download the two public series (network; run in the snapshot workflow).

- Delivered cost: EIA-923 fuel receipts as published by Catalyst Cooperative's PUDL
  (table out_eia923__fuel_receipts_costs, stable release, Parquet on AWS Open Data).
  Only seven columns are kept, and only Texas gas receipts; no plant, utility or supplier
  name leaves this step, and the raw file is not committed.
- Hub price: Henry Hub natural gas spot price, monthly, from EIA's own history file
  (RNGWHHDm.xls); FRED's copy of the same EIA series (MHHNGSP) is the fallback.
"""

from __future__ import annotations

import csv
import io
import tempfile
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

PUDL = (
    "https://s3.us-west-2.amazonaws.com/pudl.catalyst.coop/stable/"
    "out_eia923__fuel_receipts_costs.parquet"
)
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=MHHNGSP"
EIA_HUB = "https://www.eia.gov/dnav/ng/hist_xls/RNGWHHDm.xls"
COLUMNS = [
    "report_date",
    "plant_id_eia",
    "state",
    "fuel_type_code_pudl",
    "fuel_cost_per_mmbtu",
    "fuel_received_units",
    "fuel_mmbtu_per_unit",
]
UA = {"User-Agent": "tx-gas-price-three-ways"}


def _stamp() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%d")


def hub_rows(text: str) -> list[tuple[str, float]]:
    """FRED CSV (observation_date, MHHNGSP) to (YYYY-MM, price); skips missing values."""
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        date = r.get("observation_date") or r.get("DATE") or ""
        value = r.get("MHHNGSP", "")
        if date and value not in ("", "."):
            out.append((date[:7], float(value)))
    return out


def excel_month(serial: float) -> str:
    """Excel 1900-system serial date to YYYY-MM (serial 1 is 1900-01-01; day 0 is 1899-12-30)."""
    from datetime import date, timedelta

    return (date(1899, 12, 30) + timedelta(days=int(serial))).strftime("%Y-%m")


def _eia_rows() -> list[tuple[str, float]]:  # pragma: no cover - network
    import xlrd  # only needed here: pip install xlrd

    with urllib.request.urlopen(urllib.request.Request(EIA_HUB, headers=UA), timeout=120) as r:
        book = xlrd.open_workbook(file_contents=r.read())
    sheet = book.sheet_by_name("Data 1")
    out = []
    for i in range(sheet.nrows):
        when, price = sheet.cell_value(i, 0), sheet.cell_value(i, 1)
        if isinstance(when, float) and isinstance(price, float):
            out.append((excel_month(when), price))
    return out


def fetch_hub(destination: Path) -> Path:  # pragma: no cover - network
    try:
        rows, source = _eia_rows(), EIA_HUB
    except Exception as error:  # noqa: BLE001 - fall back to FRED's copy of the EIA series
        print(f"EIA file failed ({error}); trying FRED")
        with urllib.request.urlopen(urllib.request.Request(FRED, headers=UA), timeout=120) as r:
            rows, source = hub_rows(r.read().decode("utf-8-sig")), FRED
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / "henry_hub_monthly.csv"
    with path.open("w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["month", "price_per_mmbtu"])
        w.writerows(rows)
    (destination / "henry_hub_monthly_SOURCE.txt").write_text(
        f"Retrieved {_stamp()} (UTC) from {source}\n"
        "Henry Hub Natural Gas Spot Price, dollars per million Btu, monthly "
        "(U.S. Energy Information Administration).\n"
    )
    return path


def fetch_pudl(first_year: int, last_year: int, destination: Path) -> Path:  # pragma: no cover
    import pyarrow.parquet as pq  # only needed here: pip install pyarrow

    with tempfile.NamedTemporaryFile(suffix=".parquet") as tmp:
        request = urllib.request.Request(PUDL, headers=UA)
        with urllib.request.urlopen(request, timeout=900) as r:
            while chunk := r.read(1 << 20):
                tmp.write(chunk)
        tmp.flush()
        table = pq.read_table(tmp.name, columns=COLUMNS)
    rows = table.to_pylist()
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / "pudl_tx_gas_receipts.csv"
    kept = 0
    with path.open("w", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            day = str(r["report_date"])[:10]
            if r["state"] != "TX" or r["fuel_type_code_pudl"] != "gas":
                continue
            if not first_year <= int(day[:4]) <= last_year:
                continue
            r["report_date"] = day
            w.writerow({k: ("" if r[k] is None else r[k]) for k in COLUMNS})
            kept += 1
    print(f"kept {kept} Texas gas receipts of {len(rows)} rows")
    return path
