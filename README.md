# Crop Profit Calculator

Estimate revenue, production expenses, and profit per acre or kanal. Data is stored in `profit.json` next to the code.
Use it from the command line or from the web app below.

## Web app

```bash
cd crop-profit-calculator
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The web app has the same
features as the command line: add, list, edit and delete every record type,
plus the dashboard statistics. Set the `PORT` environment variable to run
on a different port.

## Setup

```bash
cd crop-profit-calculator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests in `tests/` cover the service layer in `crop_profit_calculator.py`: adding,
editing and deleting records, validation errors and corrupted data files.

## Architecture

- `crop_profit_calculator.py` — the service layer: record rules, validation and storage
  (typed functions, `ProfitError` on bad input). The `cmd_*` functions
  at the bottom are thin command-line wrappers around it.
- `app.py` — the Flask web UI: thin routes that validate HTTP input
  and call the service. No record rules live in the routes.
- `templates/` + `static/` — the web pages and the shared design
  system (same layout, colors and components as the other projects).
- `profit.json` — the data file (created on first use; shipped with
  a small set of clearly-marked demo records).

## Command line

```bash
cd crop-profit-calculator
python3 crop_profit_calculator.py --help
```

## Commands

### Calculations

```bash
python3 crop_profit_calculator.py add-calculation --crop <crop> --season <season> --area <area> --area_unit <area_unit> --yield_per_unit <yield_per_unit> --yield_unit <yield_unit> --price_per_yield_unit <price_per_yield_unit> --seeds_cost <seeds_cost> --fertilizer_cost <fertilizer_cost> --labor_cost <labor_cost> --irrigation_cost <irrigation_cost> --other_cost <other_cost>
python3 crop_profit_calculator.py list-calculations
python3 crop_profit_calculator.py edit-calculation 1 --crop <new value>
python3 crop_profit_calculator.py delete-calculation 1
```

### Units: acre and kanal

1 acre = 8 kanal in Pakistan. Enter the area in either unit and the
yield per that unit (yield per acre, or yield per kanal). Revenue is
yield x price; profit is revenue minus seeds, fertilizer, labor,
irrigation and other costs. Every calculation shows profit **per acre**
and **per kanal**, so the two units are directly comparable.


## Data

Records are saved in `profit.json` in this folder.
