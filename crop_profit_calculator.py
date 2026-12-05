#!/usr/bin/env python3
"""Crop Profit Calculator — Estimate revenue, production expenses, and profit per acre or kanal.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules (``load_data`` / ``save_data`` plus one add/list/update/
delete set per record type). They raise :class:`ProfitError` on bad input or a
missing record instead of printing or exiting, so the command-line app
and the Flask web app (``app.py``) can both use them.

The ``cmd_*`` functions at the bottom are the thin command-line
wrappers: they turn parsed arguments into service calls and print the
results. ``app.py`` does the same for HTTP requests.

Records are stored in ``profit.json`` next to this file. Standard
library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profit.json")


class ProfitError(ValueError):
    """Raised when a crop profit calculator operation is invalid (bad input, missing record)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_data() -> dict:
    """Load the whole store from :data:`DATA_FILE`.

    Returns an empty store when the file does not exist yet, and also
    when it is corrupted (a warning is printed to stderr in that case).
    """
    if not os.path.exists(DATA_FILE):
        return {"calculations": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting with an "
                  "empty store.", file=sys.stderr)
            return {"calculations": []}
    if not isinstance(data, dict):
        return {"calculations": []}
    data.setdefault("calculations", [])
    return data


def save_data(data: dict) -> None:
    """Persist ``data`` to :data:`DATA_FILE` as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Pure helpers (no I/O)
# ---------------------------------------------------------------------------

def parse_date(value: str, name: str = "date") -> date:
    """Parse a ``YYYY-MM-DD`` string into a :class:`datetime.date`.

    Raises :class:`ProfitError` on bad input.
    """
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise ProfitError(f"invalid {name} {value!r}: expected YYYY-MM-DD")


def next_id(items: list[dict]) -> int:
    """Return the next free id for ``items``."""
    return max((t["id"] for t in items), default=0) + 1


def find_item(items: list[dict], item_id: int) -> dict | None:
    """Return the record with ``item_id``, or ``None`` when missing."""
    for item in items:
        if item["id"] == item_id:
            return item
    return None


def _req_str(value: object, label: str) -> str:
    """Require a non-blank string; raise :class:`ProfitError` otherwise."""
    text = str(value or '').strip()
    if not text:
        raise ProfitError(f"{label} is required.")
    return text


def _opt_str(value: object) -> str | None:
    """Return a stripped string, or ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


def _to_float(value: object, label: str) -> float:
    """Coerce ``value`` to a float >= 0; raise :class:`ProfitError` otherwise."""
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ProfitError(f"{label} must be a number, got {value!r}.")
    if number < 0:
        raise ProfitError(f"{label} cannot be negative.")
    return number


def _to_float_any(value: object, label: str) -> float:
    """Coerce ``value`` to a float (negatives allowed); raise :class:`ProfitError` otherwise."""
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ProfitError(f"{label} must be a number, got {value!r}.")


def _to_int(value: object, label: str) -> int:
    """Coerce ``value`` to an int >= 0; raise :class:`ProfitError` otherwise."""
    try:
        number = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ProfitError(f"{label} must be a whole number, got {value!r}.")
    if number < 0:
        raise ProfitError(f"{label} cannot be negative.")
    return number


def _to_date(value: object, label: str = "date") -> date | None:
    """Coerce ``value`` to a date (or ``None`` when blank)."""
    if value is None or str(value).strip() == '':
        return None
    if isinstance(value, date):
        return value
    return parse_date(str(value), label)


# ---------------------------------------------------------------------------
# Calculations
# ---------------------------------------------------------------------------

def add_calculation(crop: str = "", season: str = "", area: float | None = None, area_unit: str = "", yield_per_unit: float | None = None, yield_unit: str = "", price_per_yield_unit: float | None = None, seeds_cost: float = 0.0, fertilizer_cost: float = 0.0, labor_cost: float = 0.0, irrigation_cost: float = 0.0, other_cost: float = 0.0) -> dict:
    """Create a calculation, persist it and return it.

    Raises :class:`ProfitError` on invalid input.
    """
    crop = _req_str(crop, "Crop")
    season = str(season or "").strip()
    if season not in ('rabi', 'kharif', 'other'):
        raise ProfitError(f"Invalid season {season!r}: "
                        f"expected one of rabi, kharif, other.")
    area = _to_float(area, "Area")
    area_unit = str(area_unit or "").strip()
    if area_unit not in ('acre', 'kanal'):
        raise ProfitError(f"Invalid area unit {area_unit!r}: "
                        f"expected one of acre, kanal.")
    yield_per_unit = _to_float(yield_per_unit, "Yield per acre/kanal")
    yield_unit = str(yield_unit or "").strip()
    if yield_unit not in ('maund', 'kg', 'ton'):
        raise ProfitError(f"Invalid yield unit {yield_unit!r}: "
                        f"expected one of maund, kg, ton.")
    price_per_yield_unit = _to_float(price_per_yield_unit, "Price per yield unit (PKR)")
    seeds_cost = _to_float(seeds_cost, "Seeds cost (PKR)") if seeds_cost is not None and str(seeds_cost).strip() != "" else 0.0
    fertilizer_cost = _to_float(fertilizer_cost, "Fertilizer cost (PKR)") if fertilizer_cost is not None and str(fertilizer_cost).strip() != "" else 0.0
    labor_cost = _to_float(labor_cost, "Labor cost (PKR)") if labor_cost is not None and str(labor_cost).strip() != "" else 0.0
    irrigation_cost = _to_float(irrigation_cost, "Irrigation cost (PKR)") if irrigation_cost is not None and str(irrigation_cost).strip() != "" else 0.0
    other_cost = _to_float(other_cost, "Other cost (PKR)") if other_cost is not None and str(other_cost).strip() != "" else 0.0
    data = load_data()
    record = {
        "id": next_id(data["calculations"]),
        "crop": crop,
        "season": season,
        "area": area,
        "area_unit": area_unit,
        "yield_per_unit": yield_per_unit,
        "yield_unit": yield_unit,
        "price_per_yield_unit": price_per_yield_unit,
        "seeds_cost": seeds_cost,
        "fertilizer_cost": fertilizer_cost,
        "labor_cost": labor_cost,
        "irrigation_cost": irrigation_cost,
        "other_cost": other_cost,
        "created": date.today().isoformat(),
    }
    _calc = compute_profit(area, area_unit, yield_per_unit,
                             price_per_yield_unit,
                             {"seeds": seeds_cost, "fertilizer": fertilizer_cost,
                              "labor": labor_cost, "irrigation": irrigation_cost,
                              "other": other_cost})
    record.update(_calc)
    data["calculations"].append(record)
    save_data(data)
    return record


def list_calculations() -> list[dict]:
    """Return all calculations, newest first by id."""
    return sorted(load_data()["calculations"], key=lambda r: r["id"], reverse=True)


def get_calculation(calculation_id: int) -> dict | None:
    """Return the calculation with ``calculation_id``, or ``None``."""
    return find_item(load_data()["calculations"], calculation_id)


def update_calculation(calculation_id: int, crop: str | None = None, season: str | None = None, area: float | None = None, area_unit: str | None = None, yield_per_unit: float | None = None, yield_unit: str | None = None, price_per_yield_unit: float | None = None, seeds_cost: float | None = None, fertilizer_cost: float | None = None, labor_cost: float | None = None, irrigation_cost: float | None = None, other_cost: float | None = None) -> tuple[dict, list[str]]:
    """Update a calculation and return ``(record, changed)``.

    Raises :class:`ProfitError` when the calculation is missing, nothing
    changes, or a value is invalid.
    """
    data = load_data()
    record = find_item(data["calculations"], calculation_id)
    if record is None:
        raise ProfitError(f"No calculation with id {calculation_id}.")
    changed: list[str] = []
    if crop is not None:
        crop = _req_str(crop, "Crop")
        record["crop"] = crop
        changed.append("Crop")
    if season is not None:
        season = str(season or "").strip()
        if season not in ('rabi', 'kharif', 'other'):
            raise ProfitError(f"Invalid season {season!r}: "
                            f"expected one of rabi, kharif, other.")
        record["season"] = season
        changed.append("Season")
    if area is not None:
        area = _to_float(area, "Area")
        record["area"] = area
        changed.append("Area")
    if area_unit is not None:
        area_unit = str(area_unit or "").strip()
        if area_unit not in ('acre', 'kanal'):
            raise ProfitError(f"Invalid area unit {area_unit!r}: "
                            f"expected one of acre, kanal.")
        record["area_unit"] = area_unit
        changed.append("Area unit")
    if yield_per_unit is not None:
        yield_per_unit = _to_float(yield_per_unit, "Yield per acre/kanal")
        record["yield_per_unit"] = yield_per_unit
        changed.append("Yield per acre/kanal")
    if yield_unit is not None:
        yield_unit = str(yield_unit or "").strip()
        if yield_unit not in ('maund', 'kg', 'ton'):
            raise ProfitError(f"Invalid yield unit {yield_unit!r}: "
                            f"expected one of maund, kg, ton.")
        record["yield_unit"] = yield_unit
        changed.append("Yield unit")
    if price_per_yield_unit is not None:
        price_per_yield_unit = _to_float(price_per_yield_unit, "Price per yield unit (PKR)")
        record["price_per_yield_unit"] = price_per_yield_unit
        changed.append("Price per yield unit (PKR)")
    if seeds_cost is not None:
        seeds_cost = _to_float(seeds_cost, "Seeds cost (PKR)") if seeds_cost is not None and str(seeds_cost).strip() != "" else 0.0
        record["seeds_cost"] = seeds_cost
        changed.append("Seeds cost (PKR)")
    if fertilizer_cost is not None:
        fertilizer_cost = _to_float(fertilizer_cost, "Fertilizer cost (PKR)") if fertilizer_cost is not None and str(fertilizer_cost).strip() != "" else 0.0
        record["fertilizer_cost"] = fertilizer_cost
        changed.append("Fertilizer cost (PKR)")
    if labor_cost is not None:
        labor_cost = _to_float(labor_cost, "Labor cost (PKR)") if labor_cost is not None and str(labor_cost).strip() != "" else 0.0
        record["labor_cost"] = labor_cost
        changed.append("Labor cost (PKR)")
    if irrigation_cost is not None:
        irrigation_cost = _to_float(irrigation_cost, "Irrigation cost (PKR)") if irrigation_cost is not None and str(irrigation_cost).strip() != "" else 0.0
        record["irrigation_cost"] = irrigation_cost
        changed.append("Irrigation cost (PKR)")
    if other_cost is not None:
        other_cost = _to_float(other_cost, "Other cost (PKR)") if other_cost is not None and str(other_cost).strip() != "" else 0.0
        record["other_cost"] = other_cost
        changed.append("Other cost (PKR)")
    if changed:
        _exp = {"seeds": float(record.get("seeds_cost") or 0),
                "fertilizer": float(record.get("fertilizer_cost") or 0),
                "labor": float(record.get("labor_cost") or 0),
                "irrigation": float(record.get("irrigation_cost") or 0),
                "other": float(record.get("other_cost") or 0)}
        record.update(compute_profit(float(record["area"]), record["area_unit"],
                                     float(record["yield_per_unit"]),
                                     float(record["price_per_yield_unit"]), _exp))
    if not changed:
        raise ProfitError("Nothing to change — pass at least one field to update.")
    save_data(data)
    return record, changed


def delete_calculation(calculation_id: int) -> dict:
    """Delete a calculation and return it.

    Raises :class:`ProfitError` when the calculation is missing.
    """
    data = load_data()
    record = find_item(data["calculations"], calculation_id)
    if record is None:
        raise ProfitError(f"No calculation with id {calculation_id}.")
    data["calculations"].remove(record)
    save_data(data)
    return record



# 1 acre = 8 kanal in Pakistan.
KANAL_PER_ACRE = 8


def compute_profit(area: float, area_unit: str, yield_per_unit: float,
                   price_per_yield_unit: float,
                   expenses: dict[str, float]) -> dict:
    """Compute revenue, expenses and profit for a crop calculation.

    ``yield_per_unit`` is the yield per acre when ``area_unit`` is
    ``"acre"`` and per kanal when it is ``"kanal"``. Returns a dict
    with ``area_acres``, ``area_kanal``, ``total_yield``, ``revenue_pkr``,
    ``total_expenses_pkr``, ``profit_pkr``, ``profit_per_acre`` and
    ``profit_per_kanal`` (all rounded to 2 decimals).

    Raises :class:`ProfitError` when the area is not positive or the
    unit is unknown.
    """
    if area_unit not in ("acre", "kanal"):
        raise ProfitError(f"Invalid area unit {area_unit!r}: expected acre or kanal.")
    if area <= 0:
        raise ProfitError("Area must be greater than 0.")
    if yield_per_unit < 0 or price_per_yield_unit < 0:
        raise ProfitError("Yield and price cannot be negative.")
    area_acres = area if area_unit == "acre" else area / KANAL_PER_ACRE
    area_kanal = area * KANAL_PER_ACRE if area_unit == "acre" else area
    total_yield = yield_per_unit * area
    revenue = total_yield * price_per_yield_unit
    total_expenses = sum(float(v or 0) for v in expenses.values())
    profit = revenue - total_expenses
    return {
        "area_acres": round(area_acres, 4),
        "area_kanal": round(area_kanal, 4),
        "total_yield": round(total_yield, 2),
        "revenue_pkr": round(revenue, 2),
        "total_expenses_pkr": round(total_expenses, 2),
        "profit_pkr": round(profit, 2),
        "profit_per_acre": round(profit / area_acres, 2) if area_acres else 0,
        "profit_per_kanal": round(profit / area_kanal, 2) if area_kanal else 0,
    }


def dashboard_stats() -> dict:
    """Return ``{"calculations", "revenue", "expenses", "profit", "avg_profit_per_acre"}``."""
    data = load_data()
    revenue = sum(float(c.get("revenue_pkr") or 0) for c in data["calculations"])
    expenses = sum(float(c.get("total_expenses_pkr") or 0) for c in data["calculations"])
    profit = sum(float(c.get("profit_pkr") or 0) for c in data["calculations"])
    acres = sum(float(c.get("area_acres") or 0) for c in data["calculations"])
    return {
        "calculations": len(data["calculations"]),
        "revenue": revenue,
        "expenses": expenses,
        "profit": profit,
        "avg_profit_per_acre": round(profit / acres, 2) if acres else 0,
    }



# ---------------------------------------------------------------------------
# Command-line wrappers (thin: arguments -> service -> printed output)
# ---------------------------------------------------------------------------

def cmd_add_calculation(args: argparse.Namespace) -> int:
    """Add a calculation from parsed CLI arguments."""
    try:
        record = add_calculation(crop=args.crop, season=args.season, area=args.area, area_unit=args.area_unit, yield_per_unit=args.yield_per_unit, yield_unit=args.yield_unit, price_per_yield_unit=args.price_per_yield_unit, seeds_cost=args.seeds_cost, fertilizer_cost=args.fertilizer_cost, labor_cost=args.labor_cost, irrigation_cost=args.irrigation_cost, other_cost=args.other_cost)
    except ProfitError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added Calculation [#{record['id']}] {record.get('crop') or ''}")
    return 0


def cmd_list_calculations(args: argparse.Namespace) -> int:
    """List calculations from parsed CLI arguments."""
    records = list_calculations()
    if not records:
        print("No calculations found.")
        return 0
    for record in records:
        print(format_calculation(record))
    return 0


def cmd_delete_calculation(args: argparse.Namespace) -> int:
    """Delete a calculation from parsed CLI arguments."""
    try:
        record = delete_calculation(args.id)
    except ProfitError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted Calculation [#{record['id']}].")
    return 0


def cmd_edit_calculation(args: argparse.Namespace) -> int:
    """Edit a calculation from parsed CLI arguments."""
    try:
        record, changed = update_calculation(args.id, crop=args.crop, season=args.season, area=args.area, area_unit=args.area_unit, yield_per_unit=args.yield_per_unit, yield_unit=args.yield_unit, price_per_yield_unit=args.price_per_yield_unit, seeds_cost=args.seeds_cost, fertilizer_cost=args.fertilizer_cost, labor_cost=args.labor_cost, irrigation_cost=args.irrigation_cost, other_cost=args.other_cost)
    except ProfitError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Updated Calculation [#{record['id']}]: {', '.join(changed)}.")
    return 0


def format_calculation(record: dict) -> str:
    """Render one calculation as a line for the command line."""
    return f"[{record['id']}] Crop: {record.get('crop') or '-'} | Season: {record.get('season') or '-'} | Area: {record.get('area') or '-'} | Area unit: {record.get('area_unit') or '-'} | Yield per acre/kanal: {record.get('yield_per_unit') or '-'} | Yield unit: {record.get('yield_unit') or '-'} | Price per yield unit (PKR): {record.get('price_per_yield_unit') or '-'} | Seeds cost (PKR): {record.get('seeds_cost') or '-'} | Fertilizer cost (PKR): {record.get('fertilizer_cost') or '-'} | Labor cost (PKR): {record.get('labor_cost') or '-'} | Irrigation cost (PKR): {record.get('irrigation_cost') or '-'} | Other cost (PKR): {record.get('other_cost') or '-'}"



def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="crop_profit_calculator.py",
        description="Crop Profit Calculator — Estimate revenue, production expenses, and profit per acre or kanal.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add-calculation", help="Add a new calculation.")
    p_add.add_argument("--crop", required=True, help="Crop.")
    p_add.add_argument("--season", choices=['rabi', 'kharif', 'other'], default='rabi', help="Season.")
    p_add.add_argument("--area", type=float, required=True, help="Area.")
    p_add.add_argument("--area_unit", choices=['acre', 'kanal'], default='acre', help="Area unit.")
    p_add.add_argument("--yield_per_unit", type=float, required=True, help="Yield per acre/kanal.")
    p_add.add_argument("--yield_unit", choices=['maund', 'kg', 'ton'], default='maund', help="Yield unit.")
    p_add.add_argument("--price_per_yield_unit", type=float, required=True, help="Price per yield unit (PKR).")
    p_add.add_argument("--seeds_cost", type=float, default=0.0, help="Seeds cost (PKR).")
    p_add.add_argument("--fertilizer_cost", type=float, default=0.0, help="Fertilizer cost (PKR).")
    p_add.add_argument("--labor_cost", type=float, default=0.0, help="Labor cost (PKR).")
    p_add.add_argument("--irrigation_cost", type=float, default=0.0, help="Irrigation cost (PKR).")
    p_add.add_argument("--other_cost", type=float, default=0.0, help="Other cost (PKR).")
    p_add.set_defaults(func=cmd_add_calculation)

    p_list = sub.add_parser("list-calculations", help="List calculations.")
    p_list.set_defaults(func=cmd_list_calculations)

    p_del = sub.add_parser("delete-calculation", help="Delete a calculation.")
    p_del.add_argument("id", type=int, help="Record id.")
    p_del.set_defaults(func=cmd_delete_calculation)

    p_edit = sub.add_parser("edit-calculation", help="Edit a calculation.")
    p_edit.add_argument("id", type=int, help="Record id.")
    p_edit.add_argument("--crop", help="New crop.")
    p_edit.add_argument("--season", choices=['rabi', 'kharif', 'other'], help="New season.")
    p_edit.add_argument("--area", type=float, help="New area.")
    p_edit.add_argument("--area_unit", choices=['acre', 'kanal'], help="New area unit.")
    p_edit.add_argument("--yield_per_unit", type=float, help="New yield per acre/kanal.")
    p_edit.add_argument("--yield_unit", choices=['maund', 'kg', 'ton'], help="New yield unit.")
    p_edit.add_argument("--price_per_yield_unit", type=float, help="New price per yield unit (pkr).")
    p_edit.add_argument("--seeds_cost", type=float, help="New seeds cost (pkr).")
    p_edit.add_argument("--fertilizer_cost", type=float, help="New fertilizer cost (pkr).")
    p_edit.add_argument("--labor_cost", type=float, help="New labor cost (pkr).")
    p_edit.add_argument("--irrigation_cost", type=float, help="New irrigation cost (pkr).")
    p_edit.add_argument("--other_cost", type=float, help="New other cost (pkr).")
    p_edit.set_defaults(func=cmd_edit_calculation)


    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
