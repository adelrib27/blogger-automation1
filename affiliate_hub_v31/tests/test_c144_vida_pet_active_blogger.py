"""C144/C188: real Vida Pet Prática Blogger blog vs universal C69 methodology.

C144 proved the blog is a real active CMS identity distinct from the C69
methodology; C188 completed its V31 onboarding (registered route + sub_id
campaign, request disabled pending DRAFT homologation). Offline only.
"""
from __future__ import annotations

import copy
import unittest

from affiliate_hub_v31 import editorial_scope_validation as gate, routing


class VidaPetRealBlogIdentityTests(unittest.TestCase):
    def setUp(self):
        self.policy = gate.load_policy()
        self.deleted = gate.load_tombstones(self.policy)
        self.blog = next(x for x in self.policy["blogger"]["current_targets"]
                         if x["site_key"] == "blogger_vida_pet_pratica")

    def test_real_active_blog_is_not_a_deleted_tombstone(self):
        self.assertEqual(self.blog["id"], "8052455848487624244")
        self.assertEqual(self.blog["name"], "Vida Pet Prática")
        self.assertEqual(len(self.deleted["deleted_blogs"]), 24)
        self.assertNotIn(self.blog["id"],
                         {x["blog_id"] for x in self.deleted["deleted_blogs"]})
        existing = self.deleted["existing_active_blogger_not_onboarded"]
        self.assertEqual(existing["blog_id"], self.blog["id"])
        self.assertEqual(
            existing["state"],
            "EXISTING_ACTIVE_BLOGGER_ONBOARDED_V31_ROUTE_REGISTERED_C188")

    def test_connected_blogger_inventory_after_onboarding(self):
        self.assertEqual(len(self.policy["blogger"]["current_targets"]), 5)
        self.assertEqual(
            self.policy["blogger"]["connected_active_blogs_pending_onboarding"], [])
        self.assertEqual(self.policy["snapshot_counts"]["blogger_active_connected_non_excluded"], 5)
        self.assertEqual(self.policy["snapshot_counts"]["blogger_active_pending_v31_onboarding"], 0)
        self.assertEqual(self.policy["snapshot_counts"]["blogger_connected_verified_cms_total"], 6)
        self.assertEqual(len(self.policy["wordpress"]["current_targets"]), 3)

    def test_registered_route_in_scope_without_write_permission(self):
        route = routing.sites()["blogger_vida_pet_pratica"]
        self.assertEqual(gate.scope_status(self.policy, route), "IN_SCOPE")
        quality = {flag: True for flag in gate.REQUIRED_FLAGS}
        quality["manual_live_requested"] = False
        preflight = gate.evaluate_preflight(
            self.policy, route, quality, site_key="blogger_vida_pet_pratica")
        self.assertEqual(preflight["status"], "PREFLIGHT_ONLY_NOT_AUTHORIZED")
        self.assertFalse(preflight["allows_cms_write"])
        self.assertFalse(preflight["allows_live"])
        self.assertFalse(preflight["allows_affiliate_mutation"])

    def test_spoofed_identity_does_not_acquire_v31_writer_permissions(self):
        real_target = self.policy["blogger"]["current_targets"][0]
        route = {"site_key": real_target["site_key"], "platform": "blogger",
                 "identifier": self.blog["id"], "campaign": "fake",
                 "publish_enabled": False}
        self.assertEqual(gate.scope_status(self.policy, route),
                         "ROUTE_IDENTITY_MISMATCH")
        self.assertFalse(gate.is_route_in_active_scope(route))

    def test_universal_methodology_is_not_a_blog_identity(self):
        method = self.policy["universal_reference_methodology"]
        self.assertIn("Evidence Engine", method["components"])
        self.assertIn("UNIVERSAL", method["architectural_status"])
        self.assertIn("CMS ID 8052455848487624244", method["origin_context"])

    def test_onboarding_state_cannot_be_forged_by_policy_change(self):
        tampered = copy.deepcopy(self.policy)
        tampered["blogger"]["connected_active_blogs_pending_onboarding"] = [{
            "site_key": "blogger_vida_pet_pratica", "id": self.blog["id"],
            "name": "Vida Pet Prática",
            "url": "https://vida-pet-pratica.blogspot.com/",
            "cms_verified": True, "route_registered": False,
            "campaign_verified": False,
            "editorial_status": "CMS_ACTIVE_ONBOARDING_REQUIRED_NO_CMS_WRITES"}]
        with self.assertRaises(gate.EditorialScopeError):
            gate.validate_policy(tampered)

    def test_50_simulations_include_all_24_deleted(self):
        cases = gate.simulation_cases(self.policy)
        self.assertEqual(len(cases), 50)
        report = gate.run_simulations(policy=self.policy, count=50)
        self.assertEqual(report["passed"], 50)
        self.assertEqual(report["outcomes"]["DELETED_BY_OWNER"], 24)
        self.assertFalse(report["live_authorized"])
        self.assertEqual(report["cms_writes"], 0)


if __name__ == "__main__":
    unittest.main()
