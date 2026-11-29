import unittest
from unittest.mock import Mock
from affiliate_hub_v31.editorial_cadence import draft_window_status
from affiliate_hub_v31.cadence_readiness import report
from affiliate_hub_v31.routing import sites

class CadencePreflightTests(unittest.TestCase):
    def setUp(self):
        self.route=sites()["blogger_limpeza"]
        self.policy={"max_drafts_per_day":1,"daily_research_attempts":3}
        self.state=Mock()
        self.state.count_draft_attempts_today.return_value=0
        self.state.list_fresh_ready.return_value=[]
        self.state.has_research_capacity.return_value=True
    def status(self):
        return draft_window_status(state=self.state,route=self.route,profile=self.policy,now_epoch=1795910400)
    def test_no_interval_still_checks_daily_cap(self):
        self.state.count_draft_attempts_today.return_value=1
        self.assertEqual(self.status(),"DAILY_CAP")
        self.state.has_research_capacity.assert_not_called()
    def test_no_interval_still_checks_research(self):
        self.state.has_research_capacity.return_value=False
        self.assertEqual(self.status(),"RESEARCH_BUDGET")
        self.state.latest_draft_attempt.assert_not_called()
    def test_ready_precedes_research_budget(self):
        self.state.list_fresh_ready.return_value=[{"product_key":"shopee:1:2"}]
        self.assertEqual(self.status(),"DUE")
        self.state.has_research_capacity.assert_not_called()
    def test_inventory_pilot_only_used_is_not_new_offer(self):
        sku="shopee:1:2"
        def query(sql,params):
            self.assertTrue(sql.strip().upper().startswith("SELECT"))
            if "GROUP BY product_key,status" in sql:
                return [{"product_key":sku,"status":"USED","n":1}]
            if "COUNT(*) AS n" in sql:
                return [{"n":1}]
            self.fail("unexpected query")
        key=self.route["site_key"]
        x=report(query=query,routes={key:self.route},profiles={key:{**self.policy,"offers":{sku:{}}}},
                 regular=set(),pilots={key},now_epoch=1795910400)
        row=x["reports"][0]
        self.assertEqual(row["configured_offers_without_job"],0)
        self.assertEqual(row["window_status"],"DAILY_CAP")
        self.assertFalse(row["regular_request_enabled"])
        self.assertFalse(row["cadence_homologated"])
        self.assertFalse(x["automatic_live_authorized"])
