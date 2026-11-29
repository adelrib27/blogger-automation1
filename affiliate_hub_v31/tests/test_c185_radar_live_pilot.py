import hashlib
import unittest
from pathlib import Path
from affiliate_hub_v31 import autonomous_live as live
from affiliate_hub_v31.audit_draft_pilots import _wordpress_outcome
from affiliate_hub_v31.tests.test_c145_audit_draft_pilots import used, FakeWordPress
from affiliate_hub_v31.routing import sites

class RadarLivePilotTests(unittest.TestCase):
    def setUp(self):
        self.env={"V31_AUTODRAFT_ACTIVE":"true","V31_AUTOLIVE_ACTIVE":"false",
            "V31_AUTOLIVE_PILOT_SITE":live.RADAR,
            "V31_AUTO_LIVE_APPROVED_POLICY_SHA256":hashlib.sha256(live.RADAR_POLICY_PATH.read_bytes()).hexdigest()}
    def test_scope_hash_arm_and_daily_limit(self):
        _,limits=live.radar_pilot_gate(live.RADAR,env=self.env,preflight=True)
        self.assertEqual(limits,{"max_attempts_per_utc_day":1,"minimum_interval_seconds":86400,"minimum_article_words":350})
        with self.assertRaises(live.LivePolicyError):
            live.radar_pilot_gate(live.RADAR,env=self.env)
        self.env["V31_AUTOLIVE_ACTIVE"]="true"
        live.radar_pilot_gate(live.RADAR,env=self.env)
        with self.assertRaises(live.LivePolicyError):
            live.radar_pilot_gate("wordpress_casa_decoracao",env=self.env)
        self.env["V31_AUTO_LIVE_APPROVED_POLICY_SHA256"]="0"*64
        with self.assertRaises(live.LivePolicyError):
            live.radar_pilot_gate(live.RADAR,env=self.env)
    def test_audit_accepts_exact_published_receipt_not_ambiguous(self):
        route=sites()[live.RADAR]
        row=used(route,live_attempt_status="PUBLISHED",live_post_id="321",live_policy_sha256="a"*64)
        self.assertEqual(_wordpress_outcome(row,route,FakeWordPress(route,status="publish")),"LIVE_VERIFIED")
        self.assertEqual(_wordpress_outcome(row,route,FakeWordPress(route)),"LIVE_STATUS_CONFLICT")
        self.assertEqual(_wordpress_outcome({**row,"live_attempt_status":"FAILED"},route,FakeWordPress(route)),"LIVE_LEDGER_RECONCILIATION_REQUIRED")
        self.assertEqual(_wordpress_outcome(used(route),route,FakeWordPress(route,status="publish")),"EXISTING_NON_DRAFT_POST")
    def test_preflight_uses_select_and_denies_failed_or_expired(self):
        class State:
            def __init__(self,row): self.row=row
            def _call(self,sql,params):
                assert sql.strip().upper().startswith("SELECT")
                return [self.row]
        kwargs=dict(tenant={"site_key":live.RADAR,"campaign":"radarwp"},fingerprint="a"*64,
            post_id="406",limits={"minimum_interval_seconds":86400,"max_attempts_per_utc_day":1},now=1800000000)
        live.attempt_window_readonly(State({"fresh":1,"paused":0,"used":0}),**kwargs)
        for row in ({"fresh":0,"paused":0,"used":0},{"fresh":1,"paused":1,"used":0},{"fresh":1,"paused":0,"used":1}):
            with self.assertRaises(live.LivePolicyError):
                live.attempt_window_readonly(State(row),**kwargs)
    def test_manual_workflow_has_no_cron_or_push_and_protected_environment(self):
        root=Path(__file__).resolve().parents[2]
        body=(root/".github/workflows/v31_radar_live_pilot.yml").read_text()
        self.assertIn("workflow_dispatch:",body)
        self.assertNotIn("  push:",body)
        self.assertNotIn("  schedule:",body)
        self.assertIn("environment: v31-autonomous-live",body)
        self.assertIn("--radar-pilot --preflight",body)
