import unittest, json, copy
from pathlib import Path
from datetime import date
from market_update import make_report, update, forecast, parse_csv, key

class MarketTests(unittest.TestCase):
    def setUp(self):
        self.state=json.loads(Path("market-seed-state.json").read_text())
    def test_observed_snapshot(self):
        r=make_report(self.state)
        self.assertEqual(r["count"],530)
        self.assertEqual(r["source_date"],"2026-12-29")
        self.assertEqual(sum(x["matched"] for x in r["summaries"]),127)
        self.assertEqual(sum(x["unchanged"] for x in r["summaries"]),127)
        self.assertEqual(sum(x["down"] for x in r["summaries"]),0)
        self.assertEqual(sum(x["change"] is None for x in r["items"]),403)
        self.assertEqual(r["history_days"],2)
    def test_update_and_change(self):
        snapshot=copy.deepcopy(self.state["snapshots"][-1]);snapshot["date"]="2026-12-30"
        item=snapshot["items"][0];item["price"]-=1
        update(self.state,snapshot)
        r=make_report(self.state)
        self.assertEqual(next(x for x in r["items"] if key(x)==key(item))["change"],-1)
        self.assertEqual(sum(x["matched"] for x in r["summaries"]),530)
        update(self.state,snapshot)
        self.assertEqual(len(self.state["snapshots"]),3)
        with self.assertRaises(ValueError):update(self.state,self.state["snapshots"][0])
    def test_insufficient_or_flat_history(self):
        self.assertEqual(forecast([100]*29)["status"],"insufficient_history")
        self.assertEqual(forecast([100]*30)["status"],"baseline_preferred")
        self.assertEqual(forecast(list(range(100,140)))["status"],"research_forecast")
    def test_invalid_feed(self):
        with self.assertRaises(ValueError):parse_csv(b"date,category,product,variant,price_inr\n2026-12-29,Cement,test,50kg,-1",now=date(2026,12,29))
if __name__=="__main__":unittest.main()
