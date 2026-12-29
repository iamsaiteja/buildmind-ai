"""Daily public market observations, exact-SKU changes and cautious research forecasts."""
import argparse, csv, io, json, math, statistics, urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

SOURCE = "https://clyfthome.com/prices.csv"
ATTRIBUTION = "Clyft Hyderabad construction material prices, clyfthome.com/prices"
INDEX = "https://clyfthome.com/prices/hyderabad-construction-material-price-index"
UNITS = {"Cement":"bag", "Steel":"kg", "AAC Blocks":"block", "Red Bricks":"brick", "Plywood":"sheet", "Wires & Cables":"coil"}

def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()

def key(row):
    return "|".join(row[k].strip().casefold() for k in ("category","product","variant"))

def parse_csv(raw, now=None):
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    if not 100 <= len(rows) <= 5000:
        raise ValueError("Incomplete or unexpectedly large source feed")
    dates = {r["date"] for r in rows}
    if len(dates) != 1:
        raise ValueError("Multiple source dates")
    day = date.fromisoformat(dates.pop())
    if day > (now or today()):
        raise ValueError("Future-dated source")
    out = []
    for row in rows:
        cat = row["category"]
        if cat not in UNITS:
            raise ValueError("Unknown unit for category")
        price = float(row["price_inr"])
        product, variant = row["product"].strip(), row["variant"].strip()
        if not (price > 0 and price <= 1_000_000 and math.isfinite(price) and product and variant and len(product) <= 160 and len(variant) <= 100):
            raise ValueError("Invalid listing")
        out.append(dict(category=cat, product=product, variant=variant, unit=UNITS[cat], price=round(price,2)))
    if set(r["category"] for r in out) != set(UNITS) or len({key(r) for r in out}) != len(out):
        raise ValueError("Missing category or duplicate exact SKU")
    return dict(date=day.isoformat(), source=SOURCE, complete=True, items=sorted(out,key=key))

def fetch():
    with urllib.request.urlopen(SOURCE, timeout=25) as r:
        raw = r.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("Source exceeds size limit")
    return parse_csv(raw)

def linear_next(xs):
    n=len(xs)
    center=(n-1)/2
    mean=statistics.mean(xs)
    slope=sum((i-center)*(v-mean) for i,v in enumerate(xs))/sum((i-center)**2 for i in range(n))
    return mean+slope*(n-center)

def forecast(values):
    # Fixed method, chronological walk-forward evaluation against last observation.
    if len(values)<30:
        return {"status":"insufficient_history","days":len(values)}
    actual, fitted, naive = [], [], []
    for i in range(len(values)-7,len(values)):
        actual.append(values[i]); fitted.append(linear_next(values[i-7:i])); naive.append(values[i-1])
    mae=lambda p: statistics.mean(abs(x-y) for x,y in zip(p,actual))
    m,b=mae(fitted),mae(naive)
    p=linear_next(values[-7:])
    result={"status":"baseline_preferred","days":len(values),"test_mae":round(m,3),"baseline_mae":round(b,3)}
    if m+0.01 < b and 0.8*values[-1] <= p <= 1.2*values[-1]:
        result.update(status="research_forecast",forecast=round(p,2))
    return result

def make_report(state, checked=None):
    snaps=sorted(state["snapshots"],key=lambda s:s["date"])
    current=snaps[-1]
    day=date.fromisoformat(current["date"])
    prior=next((s for s in reversed(snaps) if s["date"]==(day-timedelta(days=1)).isoformat()),None)
    prior_map={key(i):i["price"] for i in prior["items"]} if prior else {}
    hist={s["date"]:{key(i):i["price"] for i in s["items"]} for s in snaps}
    items=[]
    for i in current["items"]:
        k=key(i)
        previous=prior_map.get(k)
        change=round(i["price"]-previous,2) if previous is not None else None
        values=[]
        for n in range(90):
            val=hist.get((day-timedelta(days=n)).isoformat(),{}).get(k)
            if val is None: break
            values.append(val)
        model=forecast(list(reversed(values)))
        items.append({**i,"previous_price":previous,"change":change,"forecast":model})
    summaries=[]
    for c,u in UNITS.items():
        rs=[i for i in items if i["category"]==c]
        if not rs: continue
        prices=[i["price"] for i in rs]
        matched=[i for i in rs if i["change"] is not None]
        summaries.append(dict(category=c,unit=u,count=len(rs),low=min(prices),high=max(prices),
                              mean=round(statistics.mean(prices),2),matched=len(matched),
                              down=sum(i["change"]<0 for i in matched),up=sum(i["change"]>0 for i in matched),
                              unchanged=sum(i["change"]==0 for i in matched)))
    return dict(schema=1,city="Hyderabad",source=SOURCE,attribution=ATTRIBUTION,source_link=INDEX,
                source_date=current["date"],checked_at=checked or datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds"),
                previous_date=prior["date"] if prior else None,previous_complete=prior["complete"] if prior else False,
                coverage="City-level catalogue asking rates, delivery within Hyderabad, before GST; not individual supplier quotes.",
                count=len(items),summaries=summaries,items=items,
                comparison="Only identical category/product/variant with previous calendar-day observations; unmatched means unknown.",
                reason="The source does not publish a verified causal explanation for individual changes. No reason is inferred.",
                market_context={"date":"2026-12-28","source":INDEX,"cement_7d_change":-1.08,"cement_30d_change":-2.26,
                                "steel_30d_change":-0.12,"note":"Historical category index changes, not today's SKU price change."},
                unavailable=["Sand","Labour","RMC","Transport","Individual neighbourhood quotes"],
                forecast_note="Research forecasts run only after 30 consecutive actual days for the same variant, and only when walk-forward error beats a last-price baseline. Never used for current-rate calculations.",
                history_days=len(snaps))

def update(state, snapshot):
    old=state["snapshots"][-1]["date"] if state["snapshots"] else ""
    if snapshot["date"] < old:
        raise ValueError("Older feed rejected; keep latest verified snapshot")
    # Same day refresh replaces only that day's snapshot, never fabricates history.
    state["snapshots"]=[s for s in state["snapshots"] if s["date"]!=snapshot["date"]]+[snapshot]
    state["snapshots"]=sorted(state["snapshots"],key=lambda s:s["date"])[-90:]
    return state

def write_json(path,d):
    Path(path).write_text(json.dumps(d,ensure_ascii=False,separators=(",",":"))+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--state",required=True);p.add_argument("--report",required=True)
    p.add_argument("--csv");p.add_argument("--seed",action="store_true")
    args=p.parse_args()
    state=json.loads(Path(args.state).read_text()) if Path(args.state).exists() else {"snapshots":[]}
    snapshot=parse_csv(Path(args.csv).read_bytes()) if args.csv else fetch()
    if args.seed:
        # Dec 28 city index had 127 listings, individually matched against Dec 29 JSON/CSV.
        # Every exact variant matched at the same price; the index excludes plywood and wires.
        assert snapshot["date"]=="2026-12-29"
        prior=[i for i in snapshot["items"] if i["category"] in ("Cement","Steel","AAC Blocks","Red Bricks")]
        assert len(prior)==127
        state={"snapshots":[{"date":"2026-12-28","source":INDEX,"complete":False,"items":prior}]}
    update(state,snapshot)
    report=make_report(state)
    write_json(args.state,state)
    write_json(args.report,report)
    print(json.dumps({k:report[k] for k in ("source_date","count","previous_date","previous_complete","summaries")},indent=2))
