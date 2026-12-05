"""Crop Profit Calculator — unit tests for the service layer (crop_profit_calculator.py).

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest

Tests use a temporary data file (``crop_profit_calculator.DATA_FILE`` is pointed at
``tmp_path``), so they never touch the real data file.
"""

from __future__ import annotations

import json

import pytest

import crop_profit_calculator


@pytest.fixture(autouse=True)
def isolated_data_file(tmp_path, monkeypatch):
    """Point the service at a fresh temporary data file per test."""
    monkeypatch.setattr(crop_profit_calculator, "DATA_FILE", str(tmp_path / "profit.json"))


def test_add_calculation_happy_path():
    """Adding a calculation stores it with an id."""
    record = crop_profit_calculator.add_calculation(crop="Wheat", season="rabi", area=5.0, area_unit="acre", yield_per_unit=40.0, yield_unit="maund", price_per_yield_unit=4200.0, seeds_cost=25000.0, fertilizer_cost=40000.0, labor_cost=30000.0, irrigation_cost=15000.0, other_cost=5000.0)
    assert record["id"] == 1
    assert len(crop_profit_calculator.list_calculations()) == 1


def test_add_calculation_rejects_bad_input():
    """Invalid calculation input is refused with a clear error."""
    with pytest.raises(crop_profit_calculator.ProfitError):
        crop_profit_calculator.add_calculation(crop="Wheat", season="rabi", area=-1.0, area_unit="acre", yield_per_unit=40.0, yield_unit="maund", price_per_yield_unit=4200.0)


def test_delete_calculation_removes_and_missing_raises():
    """Deleting removes the calculation; a missing id is an error."""
    crop_profit_calculator.add_calculation(crop="Wheat", season="rabi", area=5.0, area_unit="acre", yield_per_unit=40.0, yield_unit="maund", price_per_yield_unit=4200.0, seeds_cost=25000.0, fertilizer_cost=40000.0, labor_cost=30000.0, irrigation_cost=15000.0, other_cost=5000.0)
    deleted = crop_profit_calculator.delete_calculation(1)
    assert deleted["id"] == 1
    assert crop_profit_calculator.list_calculations() == []
    with pytest.raises(crop_profit_calculator.ProfitError, match="No calculation with id 9"):
        crop_profit_calculator.delete_calculation(9)


def test_update_calculation_changes_fields():
    """Updating changes the given fields and reports them."""
    crop_profit_calculator.add_calculation(crop="Wheat", season="rabi", area=5.0, area_unit="acre", yield_per_unit=40.0, yield_unit="maund", price_per_yield_unit=4200.0, seeds_cost=25000.0, fertilizer_cost=40000.0, labor_cost=30000.0, irrigation_cost=15000.0, other_cost=5000.0)
    record, changed = crop_profit_calculator.update_calculation(1, price_per_yield_unit=4300.0)
    assert changed
    assert crop_profit_calculator.get_calculation(1)['id'] == 1


def test_update_calculation_nothing_to_change_raises():
    """Updating with no fields is an error, not a silent no-op."""
    crop_profit_calculator.add_calculation(crop="Wheat", season="rabi", area=5.0, area_unit="acre", yield_per_unit=40.0, yield_unit="maund", price_per_yield_unit=4200.0, seeds_cost=25000.0, fertilizer_cost=40000.0, labor_cost=30000.0, irrigation_cost=15000.0, other_cost=5000.0)
    with pytest.raises(crop_profit_calculator.ProfitError, match="Nothing to change"):
        crop_profit_calculator.update_calculation(1)


def test_get_calculation_missing_returns_none():
    """Looking up a missing calculation returns None."""
    assert crop_profit_calculator.get_calculation(99) is None



def test_compute_profit_per_acre_and_per_kanal():
    """Profit is reported per acre and per kanal (1 acre = 8 kanal)."""
    result = crop_profit_calculator.compute_profit(
        5.0, "acre", 40.0, 4200.0,
        {"seeds": 25000.0, "fertilizer": 40000.0, "labor": 30000.0,
         "irrigation": 15000.0, "other": 5000.0})
    assert result["total_yield"] == 200.0  # 40 maund/acre x 5 acres
    assert result["revenue_pkr"] == 840000.0
    assert result["total_expenses_pkr"] == 115000.0
    assert result["profit_pkr"] == 725000.0
    assert result["profit_per_acre"] == 145000.0
    assert result["profit_per_kanal"] == 18125.0  # per acre / 8
    assert result["area_kanal"] == 40.0


def test_compute_profit_kanal_input_matches_acre_input():
    """Entering 40 kanal gives the same profit as entering 5 acres."""
    by_acre = crop_profit_calculator.compute_profit(5.0, "acre", 40.0, 4200.0, {"seeds": 10000.0})
    by_kanal = crop_profit_calculator.compute_profit(40.0, "kanal", 5.0, 4200.0, {"seeds": 10000.0})
    assert by_acre["profit_pkr"] == by_kanal["profit_pkr"]
    assert by_acre["profit_per_acre"] == by_kanal["profit_per_acre"]
    assert by_acre["profit_per_kanal"] == by_kanal["profit_per_kanal"]


def test_compute_profit_rejects_zero_area():
    """Zero or negative area is refused."""
    with pytest.raises(crop_profit_calculator.ProfitError, match="Area must be greater than 0"):
        crop_profit_calculator.compute_profit(0, "acre", 40.0, 4200.0, {})


def test_add_calculation_stores_profit_snapshot():
    """Adding a calculation stores the computed revenue/profit figures."""
    record = crop_profit_calculator.add_calculation(
        crop="Wheat", season="rabi", area=5.0, area_unit="acre",
        yield_per_unit=40.0, yield_unit="maund", price_per_yield_unit=4200.0,
        seeds_cost=25000.0, fertilizer_cost=40000.0, labor_cost=30000.0,
        irrigation_cost=15000.0, other_cost=5000.0)
    assert record["profit_pkr"] == 725000.0
    assert record["profit_per_kanal"] == 18125.0



def test_load_data_survives_corrupted_file(tmp_path, monkeypatch):
    """A corrupted data file starts empty instead of crashing."""
    bad_file = tmp_path / "profit.json"
    bad_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(crop_profit_calculator, "DATA_FILE", str(bad_file))
    assert crop_profit_calculator.load_data() == {} or all(v == [] for v in crop_profit_calculator.load_data().values())


def test_save_and_load_round_trip():
    """Saved records load back exactly."""
    crop_profit_calculator.add_calculation(crop="Wheat", season="rabi", area=5.0, area_unit="acre", yield_per_unit=40.0, yield_unit="maund", price_per_yield_unit=4200.0, seeds_cost=25000.0, fertilizer_cost=40000.0, labor_cost=30000.0, irrigation_cost=15000.0, other_cost=5000.0)
    stored = json.loads(open(crop_profit_calculator.DATA_FILE, encoding='utf-8').read())
    assert len(stored['calculations']) == 1
    assert crop_profit_calculator.load_data()['calculations'][0]['id'] == 1
