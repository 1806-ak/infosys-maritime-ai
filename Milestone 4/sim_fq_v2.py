"""
Milestone 3 · Step 3: enhanced Freight simulators (sim_fq_v2).

Drop-in upgrade for the Freight simulators in sim_fq.py. Every simulator:
  1. lists its assumptions (shown in the app as an "Assumptions" box),
  2. reports a P10 / P50 / P90 range, not a single number,
  3. runs with a fixed seed so results repeat,
  4. reads starting values from the database with SELECT only,
  5. never writes to live data.

simulate_*() functions are pure (numbers and DataFrames in, results out) and can be
tested without the app. run_*_v2(a) wrappers read the settings dict `a` and the
database, and return {"blocks": [...], "m": {...}}, the same contract as sim_fq.py.
"""
import re
import numpy as np
import pandas as pd

DEFAULT_SEED = 42
N_RUNS = 1000
STATUS_SQL = "'In Transit','Port Congestion Delay','Anchorage Pending','Customs Hold'"
STORM_AREAS = {"Red Sea": (18.0, 40.0), "Arabian Sea": (15.0, 65.0), "Strait of Malacca": (3.5, 100.5),
               "South China Sea": (14.0, 114.0), "Bay of Biscay": (45.0, -8.0),
               "Cape of Good Hope": (-35.0, 20.0), "North Atlantic": (48.0, -35.0)}

# ----------------------------------------------------------------------------- assumptions
ASSUMPTIONS = {
    "route": [
        "Sea distances come from the land-masked sea-route graph; closed canals and straits are removed before routing.",
        "Speed 14 knots. Voyage days = distance / (14 x 24) plus average port dwell at both ends.",
        "Freight rate per tonne-nautical-mile is uncertain (lognormal, spread 18%).",
        "Fuel change moves freight cost by 40% of the fuel change; the fuel move is uncertain (normal, spread 8 points).",
        "Cost of waiting per shipment-day is uncertain (lognormal, spread 35%).",
        "The three cheapest distinct routes are compared. Lane totals add up the lane P50s; the total band is approximate.",
    ],
    "quote": [
        "Win chance at the current price is 45%. A price move x changes it to 45% x exp(-elasticity x x).",
        "Elasticity is a setting (default 2.0), sampled with spread 0.3 and kept between 0.5 and 4.",
        "Costs move with carrier rates (spread 3 points), currency (spread 3 points) and fuel (spread 8 points).",
        "The price move is sampled around your setting (spread 2 points). Expected profit = win chance x (price - cost).",
        "Open quotes keep their quoted price; the scenario changes only cost and win chance.",
    ],
    "carrier": [
        "Carrier score = rating/5 x 40 + on-time % x 0.4 - cost index x 12 - risk penalty (low 0, medium 6, high 14).",
        "Spare capacity at each alternative = 30% of its active load, reduced by the capacity shortage you set (spread 5 points).",
        "On-time % for each carrier is sampled around its database value (spread 3 points).",
        "A displaced shipment with no spare capacity pays a spot-market premium of 35% of $400 per tonne.",
        "Delay cost = on-time gap x 0.08 days x delay cost per shipment-day.",
    ],
    "weather": [
        "Wind delay per vessel = 0.25 x (wind - 12 m/s), capped at 7 days, as in the current model.",
        "Storm duration adds waiting: 0.5 days for each storm day beyond the first.",
        "Wind is sampled around your setting (normal, spread 4 m/s). Duration is gamma-distributed around your setting.",
        "Vessels inside the storm radius wait less the further they are from the centre (50% less at the edge).",
        "The storm radius is sampled around your setting (spread 10%). Demurrage per shipment-day is lognormal (spread 25%).",
    ],
    "customs": [
        "Each inbound shipment is inspected with the inspection rate you set (sampled, spread 3 points). Inspected shipments are random per run.",
        "A share of inspected shipments has missing documents (sampled, spread 2 points). Each such shipment waits extra days.",
        "Every inspected shipment waits the base dwell time (gamma, shape 4) around your setting.",
        "Missing-document delay is gamma-distributed around your setting (shape 2).",
        "Holding cost per shipment-day is lognormal around your setting (spread 15%).",
    ],
}

# ----------------------------------------------------------------------------- helpers
_WRITE_SQL = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|ATTACH|PRAGMA)\b", re.I)


def ro_query(sql):
    """Read-only access to live data. Anything other than a SELECT is refused."""
    s = sql.strip()
    if not re.match(r"^(SELECT|WITH)\b", s, re.I) or _WRITE_SQL.search(s):
        raise PermissionError("Simulators are read-only: only SELECT statements are allowed")
    import blocks as B
    return B.Q(sql)


def _g(a, key, default):
    try:
        return float(a.get(key, default))
    except (TypeError, ValueError):
        return float(default)


def _rng(seed=DEFAULT_SEED):
    return np.random.default_rng(seed)


def band(x):
    """P10 / P50 / P90 and mean of the finite values in x."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return {"p10": np.nan, "p50": np.nan, "p90": np.nan, "mean": np.nan}
    p10, p50, p90 = np.percentile(x, [10, 50, 90])
    return {"p10": float(p10), "p50": float(p50), "p90": float(p90), "mean": float(x.mean())}


def usd(x):
    x = float(x)
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e6:
        return sign + "$%.2fM" % (x / 1e6)
    if x >= 1e4:
        return sign + "$%.1fk" % (x / 1e3)
    return sign + "${:,.0f}".format(x)


def hav(lat1, lon1, lat2, lon2):
    """Great-circle distance in nautical miles."""
    p = np.pi / 180
    a = np.sin((lat2 - lat1) * p / 2) ** 2 + np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2
    return 2 * 3440.065 * np.arcsin(np.sqrt(a))


def _wrap(lon):
    return (np.asarray(lon, dtype=float) + 180) % 360 - 180


# ----------------------------------------------------------------------------- pure simulators
def simulate_route(options, tonnes, n_ship, dwell_days, rate, delay_cost, fuel_change=0.0,
                   fuel_share=0.40, seed=DEFAULT_SEED, n=N_RUNS):
    """options: list of {"name", "nm"} from the sea-route model, shortest first. Only the first three are compared."""
    opts = [o for o in list(options)[:3] if o.get("nm") is not None]
    if not opts:
        return None
    rng = _rng(seed)
    fuel = rng.normal(fuel_change, 0.08, n)
    rate_s = rate * rng.lognormal(0, 0.18, n)
    dc_s = delay_cost * rng.lognormal(0, 0.35, n)
    names, costs, rows = [], [], []
    for o in opts:
        nm = float(o["nm"])
        days = nm / (14 * 24) + dwell_days
        cost = nm * rate_s * tonnes * (1 + fuel_share * fuel) + days * dc_s * n_ship
        names.append(o["name"])
        costs.append(cost)
        rows.append({"route": o["name"], "nm": round(nm), "days": round(days, 1), **{f"cost_{k}": v for k, v in band(cost).items() if k != "mean"}})
    cost_mat = np.vstack(costs)
    cheapest = np.array(names)[cost_mat.argmin(0)]
    shares = {k: float((cheapest == k).mean()) for k in names}
    for r in rows:
        r["share_cheapest"] = shares[r["route"]]
    best = max(shares, key=shares.get)
    return {"table": pd.DataFrame(rows), "cheapest": band(cost_mat.min(0)), "best_route": best}


def simulate_quote(q, fuel, carrier, fx, price_move, elasticity, seed=DEFAULT_SEED, n=N_RUNS):
    """q: DataFrame with final_price, margin_pct, base_cost, customs_fee, fuel_surcharge (one row per quote)."""
    rng = _rng(seed)
    fuel_s = rng.normal(fuel, 0.08, n)
    car_s = rng.normal(carrier, 0.03, n)
    fx_s = rng.normal(fx, 0.03, n)
    move_s = rng.normal(price_move, 0.02, n)
    el_s = np.clip(rng.normal(elasticity, 0.3, n), 0.5, 4.0)

    p0 = q.final_price.to_numpy(float)
    c0 = p0 * (1 - q.margin_pct.to_numpy(float) / 100)
    bc = q.base_cost.to_numpy(float)
    cf = q.customs_fee.to_numpy(float)
    fs = q.fuel_surcharge.to_numpy(float)

    price = p0[None, :] * (1 + move_s[:, None])
    cost = (c0[None, :] + bc[None, :] * ((1 + car_s[:, None]) * (1 + fx_s[:, None]) - 1)
            + cf[None, :] * fx_s[:, None] + fs[None, :] * fuel_s[:, None])
    win = np.clip(0.45 * np.exp(-el_s * move_s), 0, 1)          # chance of winning each quote in this run
    margin = price - cost
    profit = (win[:, None] * margin).sum(1)                       # expected profit per run
    margin_pct = margin.sum(1) / price.sum(1)
    margin_held = (p0[None, :] - cost).sum(1) / p0.sum()          # if prices are held
    return {"profit": band(profit), "win_chance": band(win), "margin_pct": band(margin_pct),
            "margin_held": band(margin_held), "price_total": band(price.sum(1)), "cost_total": band(cost.sum(1))}


def rank_carriers(carriers, load, disrupted, loss_share, shortage, delay_cost, seed=DEFAULT_SEED, n=N_RUNS):
    """carriers: name, rating, ot, ci, risk_level. load: carrier, shipments, tonnes (active load)."""
    c = carriers.copy()
    risk = c.risk_level.astype(str).str.lower().map({"low": 0, "medium": 6, "high": 14}).fillna(6)
    c["score"] = c.rating / 5 * 40 + c.ot * 0.4 - c.ci * 12 - risk
    L = load.set_index("carrier")
    if disrupted not in L.index:
        return pd.DataFrame()
    cur = c[c.name == disrupted].iloc[0]
    k_ship = int(round(L.loc[disrupted, "shipments"] * loss_share))
    t_avg = float(L.loc[disrupted, "tonnes"] / max(L.loc[disrupted, "shipments"], 1))
    alts = c[(c.name != disrupted) & c.name.isin(L.index)]
    rng = _rng(seed)
    short = np.clip(rng.normal(shortage, 0.05, n), 0, 0.9)
    rows = []
    for r in alts.itertuples():
        cap = np.floor(0.30 * L.loc[r.name, "shipments"] * (1 - short))
        ot = r.ot + rng.normal(0, 3, n)
        placed = np.minimum(k_ship, cap)
        gap = np.maximum(0, cur.ot - ot)
        cost = placed * (gap * 0.08 * delay_cost + (r.ci - cur.ci) * t_avg * 400) + (k_ship - placed) * t_avg * 400 * 0.35
        rows.append({"carrier": r.name, "score": round(r.score, 1), "on_time_p50": float(np.median(ot)),
                     "spare_cap_p50": float(np.median(cap)), "placed_p50": float(np.median(placed)),
                     **{f"cost_{k}": v for k, v in band(cost).items() if k != "mean"}})
    d = pd.DataFrame(rows)
    if not len(d):
        return d
    return d.sort_values(["cost_p50", "score"], ascending=[True, False]).reset_index(drop=True)


def simulate_weather(dist_nm, wind, duration_days, radius_nm, demurrage, seed=DEFAULT_SEED, n=N_RUNS):
    """dist_nm: distance of each vessel from the storm centre."""
    rng = _rng(seed)
    w = rng.normal(wind, 4, n)
    dur = rng.gamma(4, max(duration_days, 0.25) / 4, n)
    rad = np.clip(rng.normal(radius_nm, radius_nm * 0.1, n), 100, None)
    dem = demurrage * rng.lognormal(0, 0.25, n)
    dist = np.asarray(dist_nm, dtype=float)
    inside = dist[None, :] <= rad[:, None]
    delay_w = np.minimum(7.0, np.maximum(0.0, 0.25 * (w - 12)))
    wait = delay_w[:, None] * (1 - np.clip(dist[None, :] / rad[:, None], 0, 1) * 0.5) + 0.5 * np.maximum(0, dur - 1)[:, None]
    wait = np.where(inside, wait, 0.0)
    n_in = inside.sum(1)
    cost = (wait * dem[:, None]).sum(1)
    per_vessel = np.where(n_in > 0, wait.sum(1) / np.maximum(n_in, 1), 0.0)
    return {"cost": band(cost), "vessels_hit": band(n_in), "delay_per_vessel": band(per_vessel)}


def simulate_customs(n_inbound, inspection_rate, missing_rate, missing_days, dwell_days, holding_cost,
                     seed=DEFAULT_SEED, n=N_RUNS):
    rng = _rng(seed)
    insp = np.clip(rng.normal(inspection_rate, 0.03, n), 0, 1)
    k = rng.binomial(int(n_inbound), insp)
    pm = np.clip(rng.normal(missing_rate, 0.02, n), 0, 1)
    miss = rng.binomial(k, pm)
    base = rng.gamma(4, max(dwell_days, 0.1) / 4, n)
    extra = rng.gamma(2, max(missing_days, 0.1) / 2, n)
    hold_days = k * base + miss * extra
    cost = hold_days * holding_cost * rng.lognormal(0, 0.15, n)
    return {"held": band(k), "missing_docs": band(miss), "hold_days": band(hold_days), "cost": band(cost)}


# ----------------------------------------------------------------------------- UI helpers
def _assume_box(key):
    import blocks as B
    return B.callout("\n".join("• " + x for x in ASSUMPTIONS[key]), "info", "Assumptions")


def _range(b, fmt=usd):
    return f"{fmt(b['p10'])} to {fmt(b['p90'])}"


def _publish_last(key, df):
    """Keep sim_fq.LAST in step, so the Monte Carlo panels in mc_sims.py keep working."""
    try:
        import sim_fq
        sim_fq.LAST[key] = df
    except Exception:
        pass


# ----------------------------------------------------------------------------- wrappers (app)
def _lanes(limit):
    s = ro_query("SELECT shipment_id, origin_port o, dest_port d, weight_kg/1000.0 t FROM shipments "
                 "WHERE status IN (%s)" % STATUS_SQL)
    p = ro_query("SELECT port_name, lat, lon, avg_dwell_days dw FROM ports")
    pm = {r.port_name: r for r in p.itertuples()}
    s = s[s.o.isin(pm) & s.d.isin(pm) & (s.o != s.d)]
    lanes = (s.groupby(["o", "d"], as_index=False)
               .agg(n=("shipment_id", "count"), t=("t", "sum"))
               .sort_values("n", ascending=False).head(limit))
    return lanes, pm


def run_route_v2(a):
    import blocks as B
    import seanav
    import domain_freight as D
    S = seanav.sea()
    closed = tuple(c for c in (a.get("closures") or []) if c in seanav.BLOCK_GROUPS)
    area = a.get("area") or "None"
    storms = ((*STORM_AREAS[area], 700.0),) if area in STORM_AREAS else ()
    fuel = _g(a, "fuel", 0) / 100
    rate = _g(a, "rate", 12) / 1000
    dc = _g(a, "delay_cost", 120)
    lanes, pm = _lanes(int(_g(a, "lanes", 10)))

    rows, lane_rows = [], []
    for r in lanes.itertuples():
        o, d = pm[r.o], pm[r.d]
        oo, dd = (o.lat, o.lon), (d.lat, d.lon)
        dwell = (o.dw + d.dw) * 0.5
        base = S.options(oo, dd, (), (), D._access(oo), D._access(dd)) or []
        scn = (S.options(oo, dd, closed, storms, D._access(oo), D._access(dd))
               or S.options(oo, dd, closed, (), D._access(oo), D._access(dd)) or [])
        if not base:
            continue
        b = simulate_route(base, r.t, r.n, dwell, rate, dc, 0.0)
        if not scn:
            lane_rows.append({"lane": f"{r.o} → {r.d}", "shipments": int(r.n), "route_scn": "NO ROUTE",
                              "cost_p10": np.nan, "cost_p50": np.nan, "cost_p90": np.nan,
                              "days_base": round(base[0]["nm"] / (14 * 24) + dwell, 1), "days_scn": None})
            continue
        s_ = simulate_route(scn, r.t, r.n, dwell, rate, dc, fuel)
        b0, s0 = base[0], scn[0]
        dist_cost = (float(s0["nm"]) - float(b0["nm"])) * rate * r.t * (1 + 0.40 * fuel)
        delay_cost = ((float(s0["nm"]) - float(b0["nm"])) / (14 * 24)) * dc * r.n
        cheap = s_["cheapest"]
        lane_rows.append({"lane": f"{r.o} → {r.d}", "shipments": int(r.n), "route_scn": s_["best_route"],
                          "nm_base": round(float(b0["nm"])), "nm_scn": round(float(s0["nm"])),
                          "days_base": round(float(b0["nm"]) / (14 * 24) + dwell, 1),
                          "days_scn": round(float(s0["nm"]) / (14 * 24) + dwell, 1),
                          "cost_p10": cheap["p10"], "cost_p50": cheap["p50"], "cost_p90": cheap["p90"],
                          "dist_cost": dist_cost, "delay_cost": delay_cost})
    if not lane_rows:
        return {"blocks": [B.callout("No active lanes found.", "warn")], "m": {}}
    df = pd.DataFrame(lane_rows)
    ok = df[df.route_scn != "NO ROUTE"]
    no_route = int((df.route_scn == "NO ROUTE").sum())
    tot = {k: float(ok[f"cost_{k}"].sum()) for k in ("p10", "p50", "p90")} if len(ok) else {"p10": 0, "p50": 0, "p90": 0}
    extra_days = float((ok.days_scn - ok.days_base).mean()) if len(ok) else 0.0
    _publish_last("route", ok[["lane", "dist_cost", "delay_cost"]].assign(dist_cost=ok.dist_cost, delay_cost=ok.delay_cost) if len(ok) else ok)

    bl = [_assume_box("route"),
          B.kpis(("Cheapest route cost, P10 to P90", f"{usd(tot['p10'])} to {usd(tot['p90'])}", f"median {usd(tot['p50'])}"),
                 ("Average extra days", f"{extra_days:+.1f}", "scenario vs. open sea", "Critical" if extra_days > 3 else None),
                 ("Lanes with no route", no_route, "blocked completely" if no_route else "none", "Critical" if no_route else None),
                 ("Lanes compared", len(df), f"{int(df.shipments.sum())} shipments")),
          B.table(ok.sort_values("cost_p50", ascending=False).head(20),
                  ["lane", B.num_col("shipments", "shipments", "int"), B.num_col("nm_base", "nm open", "int"),
                   B.num_col("nm_scn", "nm scenario", "int"), B.num_col("days_base", "days open", "num"),
                   B.num_col("days_scn", "days scenario", "num"), B.num_col("cost_p10", "cost P10", "money"),
                   B.num_col("cost_p50", "cost P50", "money"), B.num_col("cost_p90", "cost P90", "money"),
                   "route_scn"], title="Routes compared, lane by lane", h=420, key="rt2_t")]
    return {"blocks": bl, "m": {"lanes": len(df), "no_route": no_route, "extra_days": extra_days, "cost": tot,
                               "headline": {"label": "cheapest route cost", **tot}}}


def run_quote_v2(a):
    import blocks as B
    from blocks import TEAL
    fuel = _g(a, "pct", 0) / 100
    car = _g(a, "carrier", 0) / 100
    fx = _g(a, "fx", 0) / 100
    move = _g(a, "price", 0) / 100
    el = _g(a, "elasticity", 2.0)
    q = ro_query("SELECT quote_id, base_cost, customs_fee, fuel_surcharge, final_price, margin_pct FROM freight_quotes "
                 "WHERE final_price > 0 ORDER BY created_at DESC LIMIT 400")
    if not len(q):
        return {"blocks": [B.callout("No quotes yet.", "warn")], "m": {}}
    r = simulate_quote(q, fuel, car, fx, move, el)
    p, w, mg = r["profit"], r["win_chance"], r["margin_held"]
    bl = [_assume_box("quote"),
          B.kpis(("Expected profit, P10 to P90", _range(p), f"median {usd(p['p50'])}"),
                 ("Chance of winning a quote", f"{w['p10']:.0%} to {w['p90']:.0%}", f"median {w['p50']:.0%}"),
                 ("Margin if prices are held", f"{mg['p10']:.1%} to {mg['p90']:.1%}", f"median {mg['p50']:.1%}",
                  "Critical" if mg["p50"] < 0.05 else None),
                 ("Quotes in sample", len(q), "latest 400 with a price")),
          B.card("Expected profit range", B.chart(B.bar(["P10", "P50", "P90"], {"profit": [p["p10"], p["p50"], p["p90"]]},
                                                       colors=[TEAL]), h=240, key="qt2_c"),
                 sub="Price move, costs and elasticity all sampled around your settings")]
    return {"blocks": bl, "m": {"profit": p, "win": w, "margin_held": mg, "headline": {"label": "expected profit", **p}}}


def run_carrier_v2(a):
    import blocks as B
    loss = _g(a, "loss", 50) / 100
    short = _g(a, "shortage", 10) / 100
    dc = _g(a, "delay_cost", 120)
    c = ro_query("SELECT name, rating, on_time_pct ot, avg_cost_index ci, risk_level FROM carriers")
    load = ro_query("SELECT carrier, COUNT(*) shipments, SUM(weight_kg)/1000.0 tonnes FROM shipments "
                    "WHERE status IN (%s) AND carrier IS NOT NULL GROUP BY carrier" % STATUS_SQL)
    name = a.get("carrier")
    if not name or name not in set(load.carrier):
        if not len(load):
            return {"blocks": [B.callout("No active shipments.", "info")], "m": {}}
        name = load.sort_values("shipments", ascending=False).carrier.iloc[0]
    rk = rank_carriers(c, load, name, loss, short, dc)
    if not len(rk):
        return {"blocks": [B.callout(f"No alternative carriers with active load for {name}.", "warn")], "m": {}}
    best = rk.iloc[0]
    bl = [_assume_box("carrier"),
          B.kpis(("Carrier disrupted", name, f"{loss:.0%} of its shipments displaced"),
                 ("Best alternative", best.carrier, f"cost P50 {usd(best.cost_p50)}"),
                 ("Cost range, best option", f"{usd(best.cost_p10)} to {usd(best.cost_p90)}", None),
                 ("Capacity shortage", f"{short:.0%}", "reduces spare capacity across the market")),
          B.table(rk, ["carrier", B.num_col("score", "score", "num"), B.num_col("on_time_p50", "on-time % (median)", "num"),
                       B.num_col("spare_cap_p50", "spare capacity", "int"), B.num_col("placed_p50", "shipments placed", "int"),
                       B.num_col("cost_p10", "cost P10", "money"), B.num_col("cost_p50", "cost P50", "money"),
                       B.num_col("cost_p90", "cost P90", "money")],
                  title="Carriers ranked under this disruption (lowest cost first)", h=340, key="cr2_t")]
    return {"blocks": bl, "m": {"disrupted": name, "best": best.carrier, "headline": {"label": "cost of the outage", "p10": best.cost_p10, "p50": best.cost_p50, "p90": best.cost_p90}}}


def run_weather_v2(a):
    import blocks as B
    from blocks import AMBER
    area = a.get("area") or "Red Sea"
    la, lo = STORM_AREAS.get(area, STORM_AREAS["Red Sea"])
    wind = _g(a, "wind", 25)
    dur = _g(a, "duration", 3)
    rad = _g(a, "radius", 900)
    dem = _g(a, "demurrage", 900)
    v = ro_query("SELECT shipment_id, lat, lon FROM vessels")
    if not len(v):
        return {"blocks": [B.callout("No vessels tracked.", "warn")], "m": {}}
    dist = hav(v.lat.values, _wrap(v.lon.values), la, lo)
    r = simulate_weather(dist, wind, dur, rad, dem)
    winds = [12, 18, 24, 30, 36]
    sweep = [simulate_weather(dist, w, dur, rad, dem)["cost"]["p50"] for w in winds]
    c = r["cost"]
    bl = [_assume_box("weather"),
          B.kpis(("Vessels inside the storm", f"{r['vessels_hit']['p10']:.0f} to {r['vessels_hit']['p90']:.0f}",
                  f"of {len(v)} tracked", "Critical" if r["vessels_hit"]["p50"] > 5 else None),
                 ("Delay per vessel, P10 to P90", f"{r['delay_per_vessel']['p10']:.1f} to {r['delay_per_vessel']['p90']:.1f} days",
                  f"wind {wind:g} m/s, {dur:g} storm days"),
                 ("Demurrage + delay cost, P10 to P90", _range(c), f"median {usd(c['p50'])}")),
          B.card("Median cost vs wind speed", B.chart(B.bar([f"{w} m/s" for w in winds], {"median cost": sweep},
                                                           colors=[AMBER]), h=240, key="wx2_s"),
                 sub="Same storm duration and radius as your settings")]
    return {"blocks": bl, "m": {"hit": r["vessels_hit"], "cost": c, "delay": r["delay_per_vessel"],
                               "headline": {"label": "storm cost", **c}}}


def run_customs_v2(a):
    import blocks as B
    from blocks import VIOLET
    insp = _g(a, "inspect", 20) / 100
    miss = _g(a, "missing", 10) / 100
    mdays = _g(a, "missing_days", 3)
    dw = _g(a, "dwell", 4)
    sc = _g(a, "storage", 180)
    s = ro_query("SELECT shipment_id FROM shipments WHERE status IN (%s)" % STATUS_SQL)
    n0 = len(s)
    if not n0:
        return {"blocks": [B.callout("No inbound shipments.", "info")], "m": {}}
    r = simulate_customs(n0, insp, miss, mdays, dw, sc)
    held, cost = r["held"], r["cost"]
    bl = [_assume_box("customs"),
          B.kpis(("Shipments held, P10 to P90", f"{held['p10']:.0f} to {held['p90']:.0f}", f"of {n0} inbound",
                  "Critical" if held["p50"] > 20 else None),
                 ("Holding cost, P10 to P90", _range(cost), f"median {usd(cost['p50'])}"),
                 ("Missing-document holds", f"{r['missing_docs']['p50']:.0f}", "median per run"),
                 ("Cost per holding day", f"${sc:,.0f}", "your setting")),
          B.card("Shipments held (range)", B.chart(B.bar(["P10", "P50", "P90"],
                                                          {"held": [held["p10"], held["p50"], held["p90"]]},
                                                          colors=[VIOLET]), h=220, key="cu2_c"))]
    return {"blocks": bl, "m": {"held": held, "cost": cost, "headline": {"label": "holding cost", **cost}}}


RUN_V2 = {"route": run_route_v2, "carriers": run_carrier_v2, "weather": run_weather_v2,
          "quotes": run_quote_v2, "margin": run_quote_v2, "customs": run_customs_v2}