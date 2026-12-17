"""C65 — fila multi-site real WordPress-only (PR #212), campanhas nunca copiadas."""
import unittest
from pathlib import Path

from affiliate_hub_v31.routing import sites
from affiliate_hub_v31.site_request_queue import load_requests

ROOT=Path(__file__).resolve().parents[2]


class MultiPlatformEnrollmentTests(unittest.TestCase):
    def test_wordpress_requests_continuous_and_blogger_disabled(self):
        requests={entry["site_key"]:entry for entry in load_requests()}
        # PR #212 (2026-12-15): automações Blogger desativadas pelo
        # Adeilton; nenhum site blogger entra na fila ativa.
        self.assertTrue(all(e["platform"]=="wordpress"
                            for e in requests.values()))
        self.assertNotIn("blogger_moveis_para_cada_canto",requests)
        casa=requests["wordpress_casa_decoracao"]
        radar=requests["wordpress_radartechbr"]
        routes=sites()
        self.assertIsNone(casa["articles"])
        self.assertIsNone(radar["articles"])
        self.assertTrue(casa["enabled"] and radar["enabled"])
        self.assertNotEqual(routes[casa["site_key"]]["campaign"],
                            routes[radar["site_key"]]["campaign"])
        self.assertTrue(routes[casa["site_key"]]["identifier"].startswith("https://"))
        self.assertFalse(routes[casa["site_key"]]["publish_enabled"])
        self.assertEqual(casa["topic"],"vaso decorativo")

    def test_schedule_is_draft_only_and_can_be_paused(self):
        wf=(ROOT/".github/workflows/v31_universal_wordpress_autodraft_daily.yml").read_text()
        self.assertIn("V31_UNIVERSAL_WORDPRESS_AUTODRAFT_ENABLED != 'false'",wf)
        self.assertIn("github.event.schedule == '41 12 * * *'",wf)
        self.assertIn("CASA_WORDPRESS_APP_PASSWORD",wf)
        self.assertIn("python -m affiliate_hub_v31.automatic_wordpress_drafts",wf)
        self.assertNotIn(' --publish',wf)

if __name__=="__main__":
    unittest.main()
