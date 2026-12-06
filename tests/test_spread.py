import pytest

from tx_gas.cli import main
from tx_gas.spread import Receipt, monthly


def r(
    month: str, plant: str, mmbtu: float, cost: float | None, state: str = "TX", fuel: str = "gas"
) -> Receipt:
    return Receipt(month, plant, state, fuel, mmbtu, cost)


def test_energy_weighted_cost_and_missing_count() -> None:
    rows = [r("2026-01", "A", 300, 3.0), r("2026-01", "B", 100, 5.0), r("2026-01", "C", 50, None)]
    [m] = monthly(rows, {"2026-01": 2.5})
    assert m.weighted_cost == pytest.approx(3.5)
    assert m.median_plant_cost == pytest.approx(4.0)
    assert m.missing_cost == 1 and m.plants == 2 and m.hub == 2.5


def test_other_states_and_fuels_are_excluded() -> None:
    rows = [
        r("2026-01", "A", 100, 3.0),
        r("2026-01", "B", 100, 9.0, state="LA"),
        r("2026-01", "C", 100, 1.0, fuel="coal"),
    ]
    [m] = monthly(rows, {})
    assert m.weighted_cost == 3.0 and m.hub is None


def test_month_without_any_cost_is_skipped() -> None:
    assert monthly([r("2026-01", "A", 100, None)], {}) == []


def test_demo(capsys) -> None:  # type: ignore[no-untyped-def]
    assert main(["demo"]) == 0
    assert "household" in capsys.readouterr().out


def test_energy_from_units_times_heat_content() -> None:
    from tx_gas.spread import _mmbtu

    assert _mmbtu({"fuel_received_units": "100", "fuel_mmbtu_per_unit": "1.03"}) == 103.0
    assert _mmbtu({"fuel_received_mmbtu": "50"}) == 50.0
    assert _mmbtu({}) == 0.0


def test_synthetic_bill_moves_less_than_the_hub() -> None:
    from tx_gas.bill import Tariff, bill, pass_through

    t = Tariff(customer_charge=20.0, delivery_per_therm=0.5, supply_markup_per_therm=0.1)
    b = bill(t, 50, 3.0)
    assert b.total == pytest.approx(20 + 50 * (0.5 + 0.3 + 0.1))
    assert 0 < pass_through(t, 50, 3.0, 3.3) < 10


def test_fred_rows_skip_missing_values() -> None:
    from tx_gas.fetch import hub_rows

    text = "observation_date,MHHNGSP\n2021-01-01,2.71\n2021-02-01,.\n2021-03-01,2.62\n"
    assert hub_rows(text) == [("2021-01", 2.71), ("2021-03", 2.62)]


def test_excel_serial_month() -> None:
    from tx_gas.fetch import excel_month

    assert excel_month(44197.0) == "2021-01"  # 2021-01-01
    assert excel_month(45992.0) == "2025-12"
