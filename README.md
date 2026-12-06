# tx-gas-price-three-ways

[![tests](https://github.com/philipp-gandolfi/tx-gas-price-three-ways/actions/workflows/tests.yml/badge.svg)](https://github.com/philipp-gandolfi/tx-gas-price-three-ways/actions/workflows/tests.yml)

**When people argue about gas exports and prices, three numbers get mixed up: the hub price, the cost of gas delivered to a power plant, and a household's bill. tx-gas-price-three-ways compares the first two for Texas plants month by month, from EIA-923 receipts as published by PUDL, and shows the third only as a synthetic bill, labeled as such, so no one mistakes it for data.**

Independent open-source project. Not affiliated with or endorsed by Catalyst Cooperative, the U.S. Energy Information Administration or any exchange. Data: EIA-923 fuel receipts as cleaned and published by PUDL; hub prices from a source you choose.

Status: `alpha` · Apache 2.0 · Python 3.11–3.13 · standard library at runtime

## Try it in two minutes

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/philipp-gandolfi/tx-gas-price-three-ways?quickstart=1)

**No install:** open a codespace, wait until the terminal is ready (about two minutes), then run `tx-gas demo`. A codespace runs on the free monthly hours of your own GitHub account.

With pip:

```sh
git clone https://github.com/philipp-gandolfi/tx-gas-price-three-ways
cd tx-gas-price-three-ways
python3 -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
tx-gas demo
```

## What you will see

```text
MODEL data: invented receipts and hub prices; not EIA or market figures.
Month     Plants  Delivered  Median plant     Hub  Spread  No cost
2026-01        2       3.54          3.67    3.05   +0.49        1
2026-02        2       3.25          3.40    2.85   +0.40        0
Dollars per MMBtu. Delivered: energy-weighted cost of gas received by plants.
- A hub price is a wholesale benchmark at one trading point; delivered cost adds transport and contract terms, and differs by plant.
- Neither is a household bill: delivered prices to homes and total spending are different measures again.
- EIA does not publish fuel cost for every plant; missing costs are counted, never filled.
Third number, a SYNTHETIC bill: 60 therms at a 3.05 hub price = $71.30; supply is 34% of it. The hub moved -6.6%; this bill moves -1.7%.
```

## The problem

A change in the wholesale price at a trading hub is not the same change in what a plant pays for delivered gas, and still less the same change in a household's bill. An argument about energy exports needs to say which price it means.

## What it does

`tx-gas compare receipts.csv hub.csv` reads plant-level gas receipts (export `report_date`, `plant_id_eia`, `state`, `fuel_type_code_pudl`, `fuel_cost_per_mmbtu` and either `fuel_received_mmbtu` or `fuel_received_units` with `fuel_mmbtu_per_unit` from PUDL's fuel receipts and costs table; check the column names in your PUDL release) and a monthly hub price series, and reports for each month:

- the energy-weighted delivered cost and the median plant's cost
- the hub price and the spread between delivered cost and hub
- how many receipts had no published cost (counted, never filled)

Every report closes with the three caveats: hub is not delivered, neither is a bill, and some costs are not public.

`bill.py` adds the third number as a **synthetic** household bill: a fixed customer charge, delivery per therm and a supply charge that follows the wholesale price. The demo shows how a hub move of a given size reaches such a bill only in part. All tariff values are inputs; the demo's are invented.

## Results: Texas plants, 2021 to 2025

The notebook [`notebooks/three_prices.ipynb`](notebooks/three_prices.ipynb) prints all 60 months; a test executes it on every run. For six months, `tx-gas table data/tx_gas_monthly_2021_2025.csv --months ...` prints:

```text
Month     Plants  Delivered  Median plant     Hub  Spread  No cost
2021-01      101       2.89          2.84    2.71   +0.18        0
2021-02      104      58.75         60.17    5.35  +53.40        0
2021-03      102       3.06          2.99    2.62   +0.44        0
2025-01      118       4.13          4.16    4.13   +0.00        0
2025-06      116       2.84          2.84    3.02   -0.18        0
2025-12      117       3.19          3.24    4.26   -1.07        0
Dollars per MMBtu. Delivered: energy-weighted cost of gas received by plants.
- A hub price is a wholesale benchmark at one trading point; delivered cost adds transport and contract terms, and differs by plant.
- Neither is a household bill: delivered prices to homes and total spending are different measures again.
- EIA does not publish fuel cost for every plant; missing costs are counted, never filled.
```

Data retrieved 6 December 2026: EIA-923 receipts from PUDL's stable release, aggregated by month without plant, utility or supplier names, and the Henry Hub monthly spot price from EIA.

## Run the checks

```sh
pip install -e ".[test]" ruff==0.16.9 mypy==2.4.1
ruff check . && ruff format --check .
mypy
pytest -q
```

## Status: alpha

The household bill is synthetic: no public monthly bill series is used, so the third number shows structure, not a fact. A monthly hub average hides daily spikes, which matter most in a cold spell. EIA does not publish fuel cost for every receipt; missing costs are counted, never filled. The demo under "What you will see" runs on invented MODEL receipts.

## How this was built

Requirements, decision rules and acceptance criteria by Philipp Gandolfi. Implemented with AI coding assistants (Claude, ChatGPT); the model that builds a change never reviews it. Acceptance is based on the tests in this repository.

The review fields this project reports (problem, change, what to check, cost, comparison, review date) follow [progress-test](https://github.com/philipp-gandolfi/progress-test).

## Releases and security

Every release carries the wheel, the source archive, an SBOM and signed build provenance. Verify a download with `gh attestation verify <file> --repo philipp-gandolfi/tx-gas-price-three-ways`. Report a security problem privately, see [SECURITY.md](SECURITY.md).

## License

Apache 2.0, see [LICENSE](LICENSE).
