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
    def select(self, *, dedicated, active=True, regular=(), pilot="", now_epoch=None):
        # 2026-12-13 11:42 America/Recife (dentro da janela C187)
        if now_epoch is None:
            now_epoch = 1797172920
        env = self.env if active else {}
        with patch.dict(os.environ,env,clear=True), patch.object(q,"autonomous_sites_for_writes",return_value=set(regular)), patch.object(q,"scheduled_draft_pilot",return_value=pilot):
            return q.radar_scheduled_sites(self.profiles,dedicated=dedicated,candidates=[RADAR,OTHER],now_epoch=now_epoch)
    def test_dedicated_requires_existing_authorization(self):
        self.assertEqual(self.select(dedicated=True),[])
        self.assertEqual(self.select(dedicated=True,regular=[RADAR]),[RADAR])
        self.assertEqual(self.select(dedicated=True,pilot=RADAR),[RADAR])
        self.assertEqual(self.select(dedicated=True,regular=[OTHER],pilot=OTHER),[])
        self.assertEqual(self.select(dedicated=True,active=False,regular=[RADAR]),[])
    def test_other_crons_reserve_radar_only_while_live(self):
        # Dentro da janela o cron não dedicado é catch-up do slot.
        self.assertEqual(self.select(dedicated=False),[RADAR,OTHER])
        self.assertEqual(self.select(dedicated=False,active=False),[RADAR,OTHER])
        # Fora da janela (madrugada) o Radar continua reservado.
        madrugada = 1797138480  # 2026-12-13 02:08 America/Recife
        self.assertEqual(self.select(dedicated=False,now_epoch=madrugada),[OTHER])
        self.assertEqual(
            self.select(dedicated=True,regular=[RADAR],now_epoch=madrugada),[])
    def test_single_release_slot(self):
        root=Path(__file__).resolve().parents[2]
        text=(root/".github/workflows/v31_autonomous_draft_scheduler.yml").read_text()
        self.assertIn("cron: '30 14 * * *'",text)
        release=text.split("\n  release:\n")[1].split("\n  audit:\n")[0]
        # C187: a janela local é imposta no código chamado pelo scheduler;
        # trocar o release para o output radar_slot exige editar o
        # workflow (patch em affiliate_hub_v31/c187_workflow_patches/),
        # porque a integração GitHub não tem permissão workflows.
        self.assertIn("github.event.schedule == '30 14 * * *'",release)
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
