"""Command line: tx-gas demo | compare RECEIPTS.csv HUB.csv."""

from __future__ import annotations

import argparse
from importlib import resources
from pathlib import Path

from tx_gas import __version__
from tx_gas.bill import Tariff, bill, pass_through
from tx_gas.spread import CAVEATS, Month, monthly, read_hub, read_receipts


def render(months: list[Month]) -> str:
    lines = [
        f"{'Month':<9}{'Plants':>7}{'Delivered':>11}{'Median plant':>14}"
        f"{'Hub':>8}{'Spread':>8}{'No cost':>9}"
    ]
    for m in months:
        hub = f"{m.hub:.2f}" if m.hub is not None else "-"
        spread = f"{round(m.weighted_cost - m.hub, 2) + 0.0:+.2f}" if m.hub is not None else "-"
        lines.append(
            f"{m.month:<9}{m.plants:>7}{m.weighted_cost:>11.2f}{m.median_plant_cost:>14.2f}"
            f"{hub:>8}{spread:>8}{m.missing_cost:>9}"
        )
    lines.append("Dollars per MMBtu. Delivered: energy-weighted cost of gas received by plants.")
    lines += [f"- {c}" for c in CAVEATS]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tx-gas")
    parser.add_argument("--version", action="version", version=f"tx-gas {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="compare bundled MODEL receipts with a MODEL hub series")
    fp = sub.add_parser("fetch-pudl", help="download Texas gas receipts from PUDL (needs pyarrow)")
    fp.add_argument("--first-year", type=int, required=True)
    fp.add_argument("--last-year", type=int, required=True)
    fp.add_argument("--destination", type=Path, default=Path("fetched"))
    fh = sub.add_parser("fetch-hub", help="download the monthly Henry Hub spot price from FRED")
    fh.add_argument("--destination", type=Path, default=Path("data"))
    mo = sub.add_parser("monthly", help="write the monthly comparison to a CSV")
    mo.add_argument("receipts", type=Path)
    mo.add_argument("hub", type=Path)
    mo.add_argument("--out", type=Path, required=True)
    tb = sub.add_parser("table", help="print the published monthly aggregates, selected months")
    tb.add_argument("path", type=Path)
    tb.add_argument("--months", required=True, help="comma-separated YYYY-MM")
    c = sub.add_parser("compare", help="compare PUDL receipts with a hub price series")
    c.add_argument("receipts", type=Path)
    c.add_argument("hub", type=Path)
    c.add_argument("--state", default="TX")
    args = parser.parse_args(argv)
    if args.command == "fetch-pudl":
        from tx_gas.fetch import fetch_pudl

        print(f"Wrote {fetch_pudl(args.first_year, args.last_year, args.destination)}")
        return 0
    if args.command == "fetch-hub":
        from tx_gas.fetch import fetch_hub

        print(f"Wrote {fetch_hub(args.destination)}")
        return 0
    if args.command == "table":
        from tx_gas.spread import read_monthly

        wanted = set(args.months.split(","))
        print(render([m for m in read_monthly(args.path) if m.month in wanted]))
        return 0
    if args.command == "monthly":
        from tx_gas.spread import write_monthly

        months = monthly(read_receipts(args.receipts), read_hub(args.hub))
        write_monthly(months, args.out)
        print(render(months))
        return 0
    if args.command == "compare":
        print(render(monthly(read_receipts(args.receipts), read_hub(args.hub), args.state)))
        return 0
    base = resources.files("tx_gas").joinpath("examples")
    with resources.as_file(base) as folder:
        months = monthly(
            read_receipts(folder / "model_receipts.csv"), read_hub(folder / "model_hub.csv")
        )
    print("MODEL data: invented receipts and hub prices; not EIA or market figures.")
    print(render(months))
    tariff = Tariff(customer_charge=20.0, delivery_per_therm=0.45, supply_markup_per_therm=0.10)
    jan, feb = months[0], months[1]
    if jan.hub is not None and feb.hub is not None:
        b = bill(tariff, 60, jan.hub)
        change = pass_through(tariff, 60, jan.hub, feb.hub)
        print(
            f"Third number, a SYNTHETIC bill: 60 therms at a {jan.hub:.2f} hub price = "
            f"${b.total:.2f}; supply is {b.supply_share:.0%} of it. The hub moved "
            f"{(feb.hub / jan.hub - 1) * 100:+.1f}%; this bill moves {change:+.1f}%."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
