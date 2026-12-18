"""Frozen synthetic session v1. All cash flows are in USD."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from math import exp, log, sqrt
from random import Random
from statistics import NormalDist

from pydantic import BaseModel, ConfigDict, Field

ASSETS = {
    "FX": ("EUR/USD", "Spot OTC · achat 100 000 EUR à 1,1002", "1.1000", 5),
    "OPT": ("DEMO100", "Échéance · +C100 à 4 / −C110 à 1,50 · ×100", "105", 2),
    "BTC": ("BTC/USD", "Achat 1 BTC à 60 000 / vente 1 perp à 60 120", "61000", 2),
}
END = datetime(2025, 3, 14, 16, tzinfo=timezone.utc)
RATE = D("1.10")


def session():
    series = {}
    for seed, (key, (_, _, price, digits)) in enumerate(ASSETS.items(), 71):
        rng = Random(seed)
        value = float(price)
        rows = []
        for i in range(181):
            rows.append([(END - timedelta(minutes=i)).isoformat(), round(value, digits)])
            value *= 1 + rng.gauss(-0.00009, .00022 if key == "FX" else .0012)
        series[key] = rows[::-1]
    return dict(version=1, synthetic=True, seeds=[71,72,73], eurusd=str(RATE),
                contracts=ASSETS, series=series)


def fx(bid, ask, units):
    return (bid-ask)*units, (ask-bid)*10000, units/D(10000)


def calls(s):
    return (max(s-100, 0)-max(s-110, 0)-D("2.50"))*100


def inverse(n, entry, exit_price):
    return n*(D(1)/entry-D(1)/exit_price)


def bs(s, k, t, r, vol):
    if min(s,k,t,vol) <= 0:
        raise ValueError("Domaine Black-Scholes")
    a = vol*sqrt(t)
    d = (log(s/k)+r*t)/a+a/2
    cdf = NormalDist().cdf
    pv = k*exp(-r*t)
    call = s*cdf(d)-pv*cdf(d-a)
    return call, call-s+pv


def implied(price, s, k, t, r):
    lo, hi = 0., 8.
    if not max(0,s-k*exp(-r*t)) < price < bs(s,k,t,r,hi)[0]:
        raise ValueError("Prix hors intervalle")
    for _ in range(70):
        mid = (lo+hi)/2
        if bs(s,k,t,r,mid)[0] < price:
            lo = mid
        else:
            hi = mid
    return hi


class Ticket(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    lots: int = Field(ge=0, le=1000)
    fee: D = Field(ge=0, le=100000, decimal_places=2)


class Study(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    FX: Ticket
    OPT: Ticket
    BTC: Ticket
    shock: D = Field(ge=-90, le=100, decimal_places=2)
    funding: D = Field(ge=-100000, le=100000, decimal_places=2)
    basis: D = Field(ge=-1000, le=1000, decimal_places=2)


def flows(key, s, funding, basis):
    if key == "FX":
        return {"change": fx(s,D("1.1002"),100000)[0]}
    if key == "OPT":
        return {"intrinsèque": calls(s)+250, "prime": D(-250)}
    return {"spot": s-60000, "perp": 60120-s-basis, "funding": funding}


def evaluate(study):
    result = {}
    for key, (_, _, price, _) in ASSETS.items():
        ticket = getattr(study,key)
        def scenario(shock, basis):
            s = D(price)*(1+shock/100)
            parts = flows(key,s,study.funding,basis)
            parts["frais"] = -ticket.fee
            net = sum(parts.values())*ticket.lots
            return dict(price=str(s), unit={k:str(v) for k,v in parts.items()},
                        usd=str(net.quantize(D(".01"))), eur=str((net/RATE).quantize(D(".01"))))
        result[key] = [scenario(D(0),0), scenario(study.shock,study.basis)]
    result["total"] = [{c:str(sum(D(row[i][c]) for row in result.values()))
                        for c in ("usd","eur")} for i in (0,1)]
    return result
