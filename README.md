# OpenProcure

**Transparent, local-first purchasing and inventory planning for small and midsize manufacturers.**

OpenProcure turns an Excel workbook of raw-material stocks, daily consumption and confirmed inbound shipments into a prioritized procurement schedule. It is an early-stage open-source decision-support tool, not an ERP or automated purchasing service.

## Features

- Rolling historical daily-demand forecast, with selectable lookback.
- Service-level safety stock and theoretical reorder point.
- Time-phased projected inventory, taking dated inbound receipts into account.
- First safety-stock breach, projected stockout, proposed purchase date and arrival date.
- Order sizing based on review period, supplier minimum and lot multiple.
- Excel template/import, sample dataset, interactive local dashboard and CSV export.
- Unit, workbook round-trip and HTTP tests. MIT licensed.

## Quick start

Requires Python 3.10+ and a browser. No API keys, database or cloud account.

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m openprocure.server
```

Open http://127.0.0.1:8765. The demo loads automatically using fictional data for latex, jute backing, polyethylene and packaging rolls. Click **Download Excel template**, replace the data, select the correct planning date, and import your workbook. Template demand dates are relative to the date selected when downloaded.

Use `--port 8766` to change the local port. The server binds to loopback only and is intended for trusted, single-user local use. Do not expose it publicly: it has no authentication or production server hardening.

## Excel contract

Use an .xlsx workbook containing the exact sheet names and header order:

| Sheet | Columns |
|---|---|
| Items | sku, name, supplier, unit, on_hand, lead_days, review_days, service_level, minimum_order, lot_size |
| Demand | sku, date, quantity |
| Receipts | sku, date, quantity |

- One item per SKU; use the same unit for stock, demand and receipts.
- Use calendar-day lead and review periods (1–365). Service level is a fraction from 0.50 to 0.999 (0.95 = 95%).
- Include exactly one row per SKU per calendar day for demand, ending the day before the planning date. Include explicit zero-use days. Minimum one observation; preferably 30–90 or more.
- Record **available on-hand inventory** at the beginning of the planning date, before today's receipts and consumption.
- Receipts are confirmed inbound quantities, dated today or later. Use an empty Receipts sheet with its header if none are scheduled.
- Dates can be Excel dates or ISO YYYY-MM-DD text. Values must be finite and nonnegative. No formula cells or macros; paste values before import. Lot size must be positive. 5 MB upload limit and 50,000 rows per worksheet.
- The app reads the data in memory; it does not persist uploads. Your data is sent only to the local server. The browser can export a CSV of the calculations.

## Calculation method

For each SKU, with mean daily demand `d`, sample standard deviation `s`, fixed calendar lead time `L` and one-sided normal service-level quantile `z`:

- Daily forecast = mean of the most recent selected number of available daily observations.
- Safety stock = `z × s × sqrt(L)`. If only one observation is available, variability is assumed zero and a warning is emitted for fewer than seven observations.
- Theoretical reorder point = `d × L + safety stock`.
- Projected closing stock = opening stock + confirmed receipts arriving that day − daily forecast. Negative stock denotes an unmet requirement, not physical stock.
- Find the first projected closing-stock breach of safety stock within the planning horizon. Schedule the order `L` days before that date, or today if that date has already passed. Receipts are assumed to arrive at the beginning of the day, before consumption.
- Size the suggested order to cover the minimum projected stock in the review window starting on the proposed arrival date, restoring it to safety stock. Respect minimum order and round up to the lot multiple.
- If the breach occurs before a standard-lead-time delivery can arrive, mark **Expedite / review**. Even if later confirmed receipts mean no additional order is needed, resolve the temporary shortage manually.
- The calendar contains the first proposed order per SKU; it does not simulate repeated new orders. The graph, first risk and first stockout are based only on confirmed receipts, not proposed orders.

Example: 100 kg available, steady 10 kg/day consumption, five-day lead time, no incoming receipts and four-day review period. Safety stock is zero, reorder point is 50 kg, first negative balance occurs on planning date + 10 days. Order on planning date + 5 days; arrival on +10 days; suggested quantity 40 kg.

## Limitations and roadmap

The model assumes independent daily demand and constant lead times. It does not model seasonality, lead-time uncertainty, demand trends, capacity, payment terms, warehouse constraints, inventory reservations, prices or multi-location transfers. Service-level targets are assumptions, not guarantees; historical consumption may understate true demand during stockouts. Validate recommendations against production plans and supplier commitments. No purchase orders are automatically placed.

Potential next steps: seasonal forecasting, backtesting, variable lead-time safety stock, multi-location inventory, persistent database and repeat-order scenario simulation.

## Development

```bash
python -m unittest discover -s tests -v
```

Project layout:
- `openprocure/planning.py`: pure planning calculations
- `openprocure/workbook.py`: workbook validation and synthetic dataset
- `openprocure/server.py`: local dashboard API
- `openprocure/index.html`, `style.css`, `app.js`: browser interface
- `data/sample.xlsx`: dated fictional workbook for 2026-01-01; choose that planning date to import it
- `tests/`: automated tests

Contributions are welcome. See CONTRIBUTING.md and LICENSE. This is an initial release; no user counts, adoption claims or production deployments are asserted.
