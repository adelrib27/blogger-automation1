"""C188: Vida Pet Prática onboarded as a registered V31 Blogger route.

Offline regression only: no Blogger, Shopee, R2, D1 or live writes.
Campaign identity is the Shopee affiliate sub_id (converter.generateShortLink
subIds), unique per blog like the other seven routes; there is no Shopee-side
campaign object to create. The editorial request stays disabled until DRAFT
homologation, so onboarding alone authorizes no conversion or CMS write.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from affiliate_hub_v31 import editorial_scope_validation as gate, routing
from affiliate_hub_v31.converter import valid_campaign
from affiliate_hub_v31.site_request_queue import load_requests

ROOT = Path(__file__).resolve().parents[1]
SITE_KEY = "blogger_vida_pet_pratica"
BLOG_ID = "8052455848487624244"


class VidaPetOnboardingTests(unittest.TestCase):
    def setUp(self):
        self.policy = gate.load_policy()
        self.route = routing.sites()[SITE_KEY]

    def test_route_registered_with_unique_sub_id_campaign(self):
        self.assertEqual(self.route["platform"], "blogger")
        self.assertEqual(self.route["identifier"], BLOG_ID)
        self.assertEqual(self.route["campaign"], "vidapetpratica")
        self.assertEqual(valid_campaign(self.route["campaign"]), "VIDAPETPRATICA")
        self.assertEqual(self.route["allowed_niches"], ["pets/cuidados_acessorios"])
        self.assertIs(self.route["publish_enabled"], False)
        campaigns = [r["campaign"] for r in routing.sites().values()]
        self.assertEqual(len(campaigns), len(set(campaigns)))

    def test_scope_in_scope_but_no_write_authorized(self):
        self.assertEqual(gate.scope_status(self.policy, self.route), "IN_SCOPE")
        quality = {flag: True for flag in gate.REQUIRED_FLAGS}
        quality["manual_live_requested"] = False
        preflight = gate.evaluate_preflight(
            self.policy, self.route, quality, site_key=SITE_KEY)
        self.assertEqual(preflight["status"], "PREFLIGHT_ONLY_NOT_AUTHORIZED")
        self.assertFalse(preflight["allows_cms_write"])
        self.assertFalse(preflight["allows_live"])
        self.assertFalse(preflight["allows_affiliate_mutation"])

    def test_inventory_counts_and_pending_empty(self):
        blogger = self.policy["blogger"]
        self.assertEqual(blogger["connected_active_blogs_pending_onboarding"], [])
        self.assertIn(BLOG_ID, [x["id"] for x in blogger["current_targets"]])
        counts = self.policy["snapshot_counts"]
        self.assertEqual(counts["blogger_targets"], 5)
        self.assertEqual(counts["total_current_targets"], 8)
        self.assertEqual(counts["blogger_active_pending_v31_onboarding"], 0)

    def test_request_disabled_until_homologation(self):
        request = json.loads(
            (ROOT / "site_requests.d" / f"{SITE_KEY}.json").read_text(encoding="utf-8"))
        self.assertIs(request["enabled"], False)
        self.assertIs(request["commercial_enabled"], False)
        self.assertNotIn(SITE_KEY, [r["site_key"] for r in load_requests()])
        self.assertNotIn(SITE_KEY,
                         [r["site_key"] for r in load_requests(commercial=True)])

    def test_review_profile_staged_without_pilot_sku(self):
        profiles = json.loads(
            (ROOT / "autonomous_review_sources.json").read_text(encoding="utf-8"))
        profile = profiles[SITE_KEY]
        self.assertEqual(profile["home"], "https://vida-pet-pratica.blogspot.com/")
        self.assertEqual(profile["offers"], {})
        self.assertGreaterEqual(len(profile["model_profiles"]), 3)
        self.assertNotIn("pilot_sku", profile)

    def test_50_simulations_still_pass_without_pending_blog(self):
        report = gate.run_simulations(policy=self.policy, count=50)
        self.assertEqual(report["passed"], 50)
        self.assertEqual(report["outcomes"]["DELETED_BY_OWNER"], 24)
        self.assertNotIn("CMS_ACTIVE_ONBOARDING_REQUIRED", report["outcomes"])
        self.assertFalse(report["live_authorized"])
        self.assertEqual(report["cms_writes"], 0)


if __name__ == "__main__":
    unittest.main()
