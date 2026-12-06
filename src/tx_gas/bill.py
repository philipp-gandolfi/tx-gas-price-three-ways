"""A SYNTHETIC household gas bill, to show how little of a hub move reaches a bill.

Every number in a bill here is an input you supply; the demo values are invented. The point
is the structure: a fixed customer charge, delivery charges per therm and a gas supply charge
that follows wholesale prices with a lag. It is not a model of any utility's tariff.
"""

from __future__ import annotations

from dataclasses import dataclass

THERM_PER_MMBTU = 10.0


@dataclass(frozen=True)
class Tariff:
    customer_charge: float  # dollars per month
    delivery_per_therm: float
    supply_markup_per_therm: float  # added to the pass-through wholesale cost


@dataclass(frozen=True)
class Bill:
    therms: float
    supply_per_therm: float
    total: float
    supply_share: float


def bill(t: Tariff, therms: float, wholesale_per_mmbtu: float) -> Bill:
    supply = wholesale_per_mmbtu / THERM_PER_MMBTU + t.supply_markup_per_therm
    total = t.customer_charge + therms * (t.delivery_per_therm + supply)
    return Bill(
        therms, round(supply, 4), round(total, 2), (therms * supply) / total if total else 0.0
    )


def pass_through(t: Tariff, therms: float, hub_before: float, hub_after: float) -> float:
    """Percent change in the bill when the wholesale price moves from before to after."""
    a, b = bill(t, therms, hub_before), bill(t, therms, hub_after)
    return (b.total / a.total - 1) * 100
