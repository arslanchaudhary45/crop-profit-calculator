#!/usr/bin/env python3
"""Crop Profit Calculator — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`crop_profit_calculator`, then renders a page or
redirects. All rules (validation, ids, sorting, statuses) live in
``crop_profit_calculator.py``; nothing about records is decided here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before: python3 crop_profit_calculator.py --help
"""

import os
import sys
from datetime import date

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import crop_profit_calculator as service

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Crop Profit Calculator"
APP_TAGLINE = "Revenue, expenses and profit — per acre and per kanal"


def parse_date_field(value: str | None) -> date | None:
    """Parse a ``YYYY-MM-DD`` form value; ``None`` when blank.

    Raises :class:`service.ProfitError` on a malformed date.
    """
    value = (value or "").strip()
    if not value:
        return None
    return service.parse_date(value)


def parse_number_field(value: str | None, label: str, kind: str = "float") -> float | int | None:
    """Parse a numeric form value; ``None`` when blank."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return float(value) if kind == "float" else int(value)
    except ValueError:
        raise service.ProfitError(f"{label} must be a number, got {value!r}.")


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index() -> str:
    """Dashboard: stat cards, forms and tables for every record type."""
    calculations = service.list_calculations()
    try:
        stats = service.dashboard_stats()
    except service.ProfitError as exc:
        flash(str(exc), "error")
        stats = {}
    return render_template("index.html", stats=stats, calculations=calculations)


@app.route("/add-calculation", methods=["POST"])
def add_calculation() -> str:
    """Add a calculation from the dashboard form, then go back."""
    try:
        crop = request.form.get("crop", "")
        season = request.form.get("season", "")
        area = parse_number_field(request.form.get("area"), "Area", "float")
        area_unit = request.form.get("area_unit", "")
        yield_per_unit = parse_number_field(request.form.get("yield_per_unit"), "Yield per acre/kanal", "float")
        yield_unit = request.form.get("yield_unit", "")
        price_per_yield_unit = parse_number_field(request.form.get("price_per_yield_unit"), "Price per yield unit (PKR)", "float")
        seeds_cost = parse_number_field(request.form.get("seeds_cost"), "Seeds cost (PKR)", "float")
        fertilizer_cost = parse_number_field(request.form.get("fertilizer_cost"), "Fertilizer cost (PKR)", "float")
        labor_cost = parse_number_field(request.form.get("labor_cost"), "Labor cost (PKR)", "float")
        irrigation_cost = parse_number_field(request.form.get("irrigation_cost"), "Irrigation cost (PKR)", "float")
        other_cost = parse_number_field(request.form.get("other_cost"), "Other cost (PKR)", "float")
        record = service.add_calculation(crop=crop, season=season, area=area, area_unit=area_unit, yield_per_unit=yield_per_unit, yield_unit=yield_unit, price_per_yield_unit=price_per_yield_unit, seeds_cost=seeds_cost, fertilizer_cost=fertilizer_cost, labor_cost=labor_cost, irrigation_cost=irrigation_cost, other_cost=other_cost)
    except service.ProfitError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added calculation [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/delete-calculation/<int:record_id>", methods=["POST"])
def delete_calculation(record_id: int) -> str:
    """Delete a calculation, then go back to the list."""
    try:
        record = service.delete_calculation(record_id)
    except service.ProfitError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted calculation [#{record['id']}].", "success")
    return redirect(url_for("index"))


@app.route("/edit-calculation/<int:record_id>")
def edit_calculation_form(record_id: int) -> str:
    """Show the edit form for one calculation."""
    record = service.get_calculation(record_id)
    if record is None:
        flash(f"No calculation with id {record_id}.", "error")
        return redirect(url_for("index"))
    return render_template("edit_calculation.html", record=record)


@app.route("/edit-calculation/<int:record_id>", methods=["POST"])
def edit_calculation(record_id: int) -> str:
    """Save an edited calculation, then go back to the list."""
    current = service.get_calculation(record_id)
    if current is None:
        flash(f"No calculation with id {record_id}.", "error")
        return redirect(url_for("index"))
    try:
        crop = request.form.get("crop", "")
        season = request.form.get("season", "")
        area = parse_number_field(request.form.get("area"), "Area", "float")
        area_unit = request.form.get("area_unit", "")
        yield_per_unit = parse_number_field(request.form.get("yield_per_unit"), "Yield per acre/kanal", "float")
        yield_unit = request.form.get("yield_unit", "")
        price_per_yield_unit = parse_number_field(request.form.get("price_per_yield_unit"), "Price per yield unit (PKR)", "float")
        seeds_cost = parse_number_field(request.form.get("seeds_cost"), "Seeds cost (PKR)", "float")
        fertilizer_cost = parse_number_field(request.form.get("fertilizer_cost"), "Fertilizer cost (PKR)", "float")
        labor_cost = parse_number_field(request.form.get("labor_cost"), "Labor cost (PKR)", "float")
        irrigation_cost = parse_number_field(request.form.get("irrigation_cost"), "Irrigation cost (PKR)", "float")
        other_cost = parse_number_field(request.form.get("other_cost"), "Other cost (PKR)", "float")
        record, changed = service.update_calculation(record_id, crop=crop.strip() if crop.strip() != (current.get("crop") or '') else None, season=season if season != current.get("season") else None, area=area if area != current.get("area") else None, area_unit=area_unit if area_unit != current.get("area_unit") else None, yield_per_unit=yield_per_unit if yield_per_unit != current.get("yield_per_unit") else None, yield_unit=yield_unit if yield_unit != current.get("yield_unit") else None, price_per_yield_unit=price_per_yield_unit if price_per_yield_unit != current.get("price_per_yield_unit") else None, seeds_cost=seeds_cost if seeds_cost != current.get("seeds_cost") else None, fertilizer_cost=fertilizer_cost if fertilizer_cost != current.get("fertilizer_cost") else None, labor_cost=labor_cost if labor_cost != current.get("labor_cost") else None, irrigation_cost=irrigation_cost if irrigation_cost != current.get("irrigation_cost") else None, other_cost=other_cost if other_cost != current.get("other_cost") else None)
    except service.ProfitError as exc:
        flash(str(exc), "error")
        return redirect(url_for("edit_calculation_form", record_id=record_id))
    flash(f"Updated calculation [#{record['id']}]: {', '.join(changed)}.", "success")
    return redirect(url_for("index"))



if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
