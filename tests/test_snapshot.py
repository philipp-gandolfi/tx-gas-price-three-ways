"""The published aggregates: the table output and the notebook run on them."""

from pathlib import Path

import pytest

from tx_gas.cli import main

ROOT = Path(__file__).parents[1]
MONTHLY = ROOT / "data/tx_gas_monthly_2021_2025.csv"
needs = pytest.mark.skipif(not MONTHLY.exists(), reason="aggregates not present")
MONTHS = "2021-01,2021-02,2021-03,2025-01,2025-06,2025-12"


@needs
def test_table_matches_the_published_output(capsys: pytest.CaptureFixture[str]) -> None:
    main(["table", str(MONTHLY), "--months", MONTHS])
    assert capsys.readouterr().out == (ROOT / "results/table_selected_months.txt").read_text()


@needs
def test_notebook_runs() -> None:
    nbformat = pytest.importorskip("nbformat")
    nbclient = pytest.importorskip("nbclient")
    nb = nbformat.read(ROOT / "notebooks/three_prices.ipynb", as_version=4)
    where = {"metadata": {"path": str(ROOT / "notebooks")}}
    nbclient.NotebookClient(nb, timeout=120, kernel_name="python3", resources=where).execute()
    out = "\n".join(
        o.get("text", "") for c in nb.cells if c.cell_type == "code" for o in c.get("outputs", [])
    )
    assert "60 months, 2021-01 to 2025-12" in out and "SYNTHETIC bill" in out
