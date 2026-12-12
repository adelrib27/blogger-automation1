"""C186: single daily Radar LIVE slot; no expansion of authorized rollout."""
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from affiliate_hub_v31 import site_request_queue as q

RADAR = "wordpress_radartechbr"
OTHER = "blogger_moveis_para_cada_canto"

class RadarScheduleTests(unittest.TestCase):
    def setUp(self):
        self.env = {"V31_AUTOLIVE_ACTIVE":"true","V31_AUTOLIVE_PILOT_SITE":RADAR}
        self.profiles = {RADAR:{"draft_interval":"5m"},OTHER:{}}
    def select(self, *, dedicated, active=True, regular=(), pilot=""):
        env = self.env if active else {}
        with patch.dict(os.environ,env,clear=True), patch.object(q,"autonomous_sites_for_writes",return_value=set(regular)), patch.object(q,"scheduled_draft_pilot",return_value=pilot):
            return q.radar_scheduled_sites(self.profiles,dedicated=dedicated,candidates=[RADAR,OTHER])
    def test_dedicated_requires_existing_authorization(self):
        self.assertEqual(self.select(dedicated=True),[])
        self.assertEqual(self.select(dedicated=True,regular=[RADAR]),[RADAR])
        self.assertEqual(self.select(dedicated=True,pilot=RADAR),[RADAR])
        self.assertEqual(self.select(dedicated=True,regular=[OTHER],pilot=OTHER),[])
        self.assertEqual(self.select(dedicated=True,active=False,regular=[RADAR]),[])
    def test_other_crons_reserve_radar_only_while_live(self):
        self.assertEqual(self.select(dedicated=False),[OTHER])
        self.assertEqual(self.select(dedicated=False,active=False),[RADAR,OTHER])
    def test_single_release_slot(self):
        root=Path(__file__).resolve().parents[2]
        text=(root/".github/workflows/v31_autonomous_draft_scheduler.yml").read_text()
        self.assertIn("cron: '30 14 * * *'",text)
        release=text.split("\n  release:\n")[1].split("\n  audit:\n")[0]
        # C187: release segue o slot confirmado pela janela local, não a
        # string do cron (evento dedicado pode atrasar horas).
        self.assertIn("needs.choose-one.outputs.radar_slot == 'true'",release)
        self.assertNotIn("github.event.schedule == '30 14 * * *'",release)
        self.assertNotIn("\n  release-radar-fallback:",text)
        self.assertIn("radar_scheduled_sites(settings, dedicated=True)",text)
        self.assertIn("radar_scheduled_sites(settings, dedicated=False",text)

    def test_slot_does_not_consume_new_article_when_publication_blocked(self):
        now=1800000000
        def status(latest,today,unresolved):
            def query(sql,params):
                self.assertTrue(sql.strip().startswith("SELECT"))
                self.assertEqual(params[1:],(RADAR,"radarwp"))
                return [{"latest":latest,"today":today,"unresolved":unresolved}]
            return q.radar_live_slot_status(query,now_epoch=now)
        self.assertEqual(status(None,0,0),"DUE")
        self.assertEqual(status(now-100,1,0),"DAILY_CAP")
        self.assertEqual(status(now-86399,0,0),"MINIMUM_INTERVAL")
        self.assertEqual(status(now-86400,0,0),"DUE")
        self.assertEqual(status(now-172800,0,1),"RECONCILIATION_REQUIRED")
