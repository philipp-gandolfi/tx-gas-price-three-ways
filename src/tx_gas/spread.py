"""Monthly delivered fuel cost (EIA-923 receipts, as published by PUDL) against a hub price.

Three different numbers are often treated as one: the price at a trading hub, the cost of
gas delivered to a plant, and what a household pays on a bill. This module compares the first
two and keeps the third out of the comparison on purpose.
"""

from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

CAVEATS = [
    "A hub price is a wholesale benchmark at one trading point; delivered cost adds transport "
    "and contract terms, and differs by plant.",
    "Neither is a household bill: delivered prices to homes and total spending are different "
    "measures again.",
    "EIA does not publish fuel cost for every plant; missing costs are counted, never filled.",
]


@dataclass(frozen=True)
class Receipt:
    month: str  # YYYY-MM
    plant_id: str
    state: str
    fuel: str
    mmbtu: float
    cost_per_mmbtu: float | None


def _mmbtu(r: dict[str, str]) -> float:
    """Energy received: fuel_received_mmbtu, or units times MMBtu per unit."""
    if r.get("fuel_received_mmbtu"):
        return float(r["fuel_received_mmbtu"])
    units, per_unit = r.get("fuel_received_units"), r.get("fuel_mmbtu_per_unit")
    if units and per_unit:
        return float(units) * float(per_unit)
    return 0.0


def read_receipts(path: Path) -> list[Receipt]:
    """CSV with report_date, plant_id_eia, state, fuel_type_code_pudl, fuel_cost_per_mmbtu and
    either fuel_received_mmbtu or fuel_received_units with fuel_mmbtu_per_unit."""
    out = []
    with path.open(newline="") as handle:
        for r in csv.DictReader(handle):
            cost = r.get("fuel_cost_per_mmbtu", "")
            out.append(
                Receipt(
                    month=r["report_date"][:7],
                    plant_id=r["plant_id_eia"],
                    state=r["state"],
                    fuel=r["fuel_type_code_pudl"],
                    mmbtu=_mmbtu(r),
                    cost_per_mmbtu=float(cost) if cost not in ("", None) else None,
                )
            )
    return out


def read_hub(path: Path) -> dict[str, float]:
    """CSV with month (YYYY-MM) and price_per_mmbtu."""
    with path.open(newline="") as handle:
        return {r["month"]: float(r["price_per_mmbtu"]) for r in csv.DictReader(handle)}


@dataclass(frozen=True)
class Month:
    month: str
    plants: int
    weighted_cost: float
    median_plant_cost: float
    hub: float | None
    missing_cost: int


def monthly(receipts: list[Receipt], hub: dict[str, float], state: str = "TX") -> list[Month]:
    groups: dict[str, list[Receipt]] = defaultdict(list)
    for r in receipts:
        if r.state == state and r.fuel == "gas":
            groups[r.month].append(r)
    out = []
    for month, rs in sorted(groups.items()):
        priced = [r for r in rs if r.cost_per_mmbtu is not None and r.mmbtu > 0]
        missing = len(rs) - len(priced)
        if not priced:
            continue
        energy = sum(r.mmbtu for r in priced)
        weighted = sum(r.mmbtu * (r.cost_per_mmbtu or 0) for r in priced) / energy
        per_plant: dict[str, list[float]] = defaultdict(list)
        for r in priced:
            per_plant[r.plant_id].append(r.cost_per_mmbtu or 0)
        plant_costs = [statistics.mean(v) for v in per_plant.values()]
        out.append(
            Month(
                month=month,
                plants=len(per_plant),
                weighted_cost=round(weighted, 3),
                median_plant_cost=round(statistics.median(plant_costs), 3),
                hub=hub.get(month),
                missing_cost=missing,
            )
        )
    return out


def write_monthly(months: list[Month], path: Path) -> None:
    with path.open("w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["month", "plants", "weighted_cost", "median_plant_cost", "hub", "missing_cost"])
        for m in months:
            w.writerow(
                [m.month, m.plants, m.weighted_cost, m.median_plant_cost, m.hub, m.missing_cost]
            )


def read_monthly(path: Path) -> list[Month]:
    """The aggregated CSV written by write_monthly."""
    with path.open(newline="") as handle:
        return [
            Month(
                month=r["month"],
                plants=int(r["plants"]),
                weighted_cost=float(r["weighted_cost"]),
                median_plant_cost=float(r["median_plant_cost"]),
                hub=float(r["hub"]) if r["hub"] else None,
                missing_cost=int(r["missing_cost"]),
            )
            for r in csv.DictReader(handle)
        ]
