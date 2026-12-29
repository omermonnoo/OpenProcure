"""Pure planning functions. All quantities are in a SKU's own unit."""
from dataclasses import dataclass
from datetime import date, timedelta
from math import ceil, isfinite, sqrt
from statistics import mean, stdev, NormalDist

@dataclass(frozen=True)
class Item:
    sku: str
    name: str
    supplier: str
    unit: str
    on_hand: float
    lead_days: int
    review_days: int
    service_level: float
    minimum_order: float = 0
    lot_size: float = 1

@dataclass(frozen=True)
class Demand:
    sku: str
    day: date
    quantity: float

@dataclass(frozen=True)
class Receipt:
    sku: str
    day: date
    quantity: float

def validate(item, history, receipts, today):
    if not item.sku or not item.name or not item.unit:
        raise ValueError("SKU, name and unit must not be empty")
    if not 1 <= item.lead_days <= 365 or not 1 <= item.review_days <= 365:
        raise ValueError("Lead and review days must be between 1 and 365")
    if not 0.50 <= item.service_level <= 0.999:
        raise ValueError("Service level must be between 0.50 and 0.999")
    for n in (item.on_hand, item.minimum_order, item.lot_size):
        if not isfinite(n) or n < 0:
            raise ValueError("Stock and order constraints must be finite and nonnegative")
    if item.lot_size <= 0:
        raise ValueError("Lot size must be positive")
    if not history:
        raise ValueError("At least one daily demand observation is required")
    days = [d.day for d in history]
    if any(d.sku != item.sku or d.day >= today or not isfinite(d.quantity) or d.quantity < 0 for d in history):
        raise ValueError("Demand must be nonnegative and before the planning date")
    if len(set(days)) != len(days) or (max(days)-min(days)).days != len(days)-1:
        raise ValueError("Demand dates must be unique and consecutive; enter zero-use days")
    if max(days) != today-timedelta(days=1):
        raise ValueError("Demand history must end one day before planning date")
    if any(r.sku != item.sku or r.day < today or not isfinite(r.quantity) or r.quantity < 0 for r in receipts):
        raise ValueError("Receipts must be nonnegative, dated today or later")

def plan(item, history, receipts, today, window=30, horizon=90):
    """Suggest the first order; dates are calendar days and receipts arrive at day start."""
    validate(item, history, receipts, today)
    if not 2 <= window <= 365 or not 1 <= horizon <= 365:
        raise ValueError("Forecast window must be 2–365 days and horizon 1–365 days")
    recent = sorted(history, key=lambda x: x.day)[-window:]
    quantities = [d.quantity for d in recent]
    daily = mean(quantities)
    sigma = stdev(quantities) if len(quantities) > 1 else 0.0
    safety = NormalDist().inv_cdf(item.service_level) * sigma * sqrt(item.lead_days)
    reorder = daily * item.lead_days + safety
    inbound = {}
    for r in receipts:
        inbound[r.day] = inbound.get(r.day, 0) + r.quantity
    # Simulate far enough to size the final possible order.
    sim_days = horizon + item.lead_days + item.review_days
    balance = item.on_hand
    projected = {}
    for i in range(sim_days):
        day = today + timedelta(days=i)
        balance += inbound.get(day, 0) - daily
        projected[day] = balance
    dates = list(projected)
    first = next((d for d in dates[:horizon] if projected[d] < safety-1e-9), None)
    order_date = arrival = None
    qty = 0.0
    status = "Monitor"
    if first is not None:
        order_date = max(today, first - timedelta(days=item.lead_days))
        arrival = order_date + timedelta(days=item.lead_days)
        review_end = arrival + timedelta(days=item.review_days-1)
        lowest = min(projected[d] for d in dates if arrival <= d <= review_end)
        need = max(0.0, safety-lowest, item.minimum_order)
        qty = ceil(need/item.lot_size - 1e-12)*item.lot_size
        status = "Order today" if order_date == today else "Scheduled"
        if first < arrival:
            status = "Expedite / review"
    stockout = next((d for d in dates[:horizon] if projected[d] < -1e-9), None)
    return dict(sku=item.sku, name=item.name, supplier=item.supplier, unit=item.unit,
                on_hand=item.on_hand, forecast_daily=daily, history_days=len(quantities),
                safety_stock=safety, reorder_point=reorder, inbound=sum(inbound.values()),
                first_risk=first, stockout=stockout, order_date=order_date,
                arrival_date=arrival, order_quantity=qty, status=status,
                projected_end=projected[dates[horizon-1]],
                projection=[{"date":d.isoformat(),"stock":round(projected[d],3)} for d in dates[:horizon]],
                warning="Limited history: variability estimate is uncertain" if len(quantities)<7 else "")

def plan_all(items, demand, receipts, today, window=30, horizon=90):
    skus = [i.sku for i in items]
    if len(set(skus)) != len(skus) or not skus:
        raise ValueError("Item SKUs must be unique and at least one is required")
    if any(x.sku not in skus for x in [*demand,*receipts]):
        raise ValueError("Demand or receipt references an unknown SKU")
    results=[]
    for item in items:
        try:
            results.append(plan(item,[d for d in demand if d.sku==item.sku],
                                [r for r in receipts if r.sku==item.sku],today,window,horizon))
        except ValueError as exc:
            raise ValueError(f"{item.sku}: {exc}") from exc
    return sorted(results,key=lambda r:(r["order_date"] or date.max,r["sku"]))
