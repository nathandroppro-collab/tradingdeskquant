"""One-unit momentum benchmark on timestamped bid/ask snapshots."""
import csv
import hashlib
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from io import StringIO


def replay(text, fee):
    source = csv.DictReader(StringIO(text.lstrip("\ufeff")))
    quotes = source.fieldnames == ["utc","bid","ask"]
    if not quotes and source.fieldnames != ["utc","close"]:
        raise ValueError("En-tête attendu utc,bid,ask ou utc,close")
    rows = []
    previous_time = previous_price = None
    target = position = 0
    cash = Decimal(0)
    for line, item in enumerate(source,2):
        try:
            if None in item or None in item.values():
                raise ValueError()
            stamp = datetime.fromisoformat(item["utc"])
            if not stamp.tzinfo:
                raise ValueError()
            stamp = stamp.astimezone(timezone.utc)
            if previous_time and stamp <= previous_time:
                raise ValueError()
            bid = Decimal(item["bid" if quotes else "close"])
            ask = Decimal(item["ask"]) if quotes else bid
            if any(not x.is_finite() or not 0 < x <= 10**10 or x.as_tuple().exponent < -8
                   for x in (ask,bid)) or bid > ask:
                raise ValueError()
        except (ValueError,InvalidOperation,OverflowError):
            raise ValueError(f"Ligne {line} invalide. Vérifiez date, ordre et prix.") from None
        price = (bid+ask)/2
        trade = target-position if quotes else 0
        if trade:
            cash -= trade*(ask if trade>0 else bid)+fee
            position = target
        target = int(previous_price is not None and price>previous_price)
        rows.append(dict(utc=stamp.isoformat(), price=str(price), trade=trade,
                         execution=str(ask if trade>0 else bid) if trade else None,
                         position=position, cash=str(cash), pnl=str(cash+position*bid) if quotes else None))
        previous_time,previous_price = stamp,price
    if not rows:
        raise ValueError("Aucune observation")
    return dict(sha256=hashlib.sha256(text.encode()).hexdigest(), version=1,
                fee=str(fee), quotes=quotes, depth=False, sided_volume=False, rows=rows)
