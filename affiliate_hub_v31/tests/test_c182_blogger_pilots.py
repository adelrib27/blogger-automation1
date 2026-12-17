"""C182: profile registration is not regular enrollment or release proof."""
import json
import unittest
from affiliate_hub_v31.site_request_queue import load_requests, VERIFIER_PROFILES, reserved_pilot_sku
from affiliate_hub_v31.routing import sites
from affiliate_hub_v31.autonomous_review import checked_claims

class BloggerPilotProfilesTests(unittest.TestCase):
    def test_three_pilots_disabled_wordpress_only(self):
        keys=["blogger_cozinha_sem_complicacao","blogger_estilo","blogger_limpeza"]
        profiles=json.loads(VERIFIER_PROFILES.read_text(encoding="utf-8"))
        regular={v["site_key"] for v in load_requests()}
        pilots={v["site_key"] for v in load_requests(pilot=True)}
        for key in keys:
            with self.subTest(key=key):
                # PR #212: Blogger desativado (WordPress-only); perfis
                # históricos não entram em fila regular nem piloto.
                self.assertNotIn(key,regular)
                self.assertNotIn(key,pilots)
                self.assertFalse(sites()[key]["publish_enabled"])
                profile=profiles[key]
                self.assertNotIn("draft_interval",profile)
                sku=reserved_pilot_sku(key)
                self.assertEqual(sku,profile["pilot_sku"])
                self.assertIn(sku,profile["offers"])
                offer=profile["offers"][sku]
                self.assertGreaterEqual(len(offer["facts"]),2)
                self.assertGreaterEqual(len(offer["advice"]),6)
                self.assertTrue(70<=len(offer["meta_description"])<=170)
                self.assertTrue(offer["related"][0].startswith(profile["home"]))
    def test_profiles_require_exact_identity_and_facts(self):
        profiles=json.loads(VERIFIER_PROFILES.read_text(encoding="utf-8"))
        samples={
            "blogger_cozinha_sem_complicacao":"Mondial AFON-12L-BI 12 Litros 39cm x 32cm x 36cm",
            "blogger_estilo":"Modelador Curves 25mm bivolt automático cabo giratório de 3 metros",
            "blogger_limpeza":"Electrolux ERG26 dourado aspirador vertical ou de mão 45 minutos fora do carregador utilizando a potência mínima",
        }
        for key, sample in samples.items():
            offer=profiles[key]["offers"][profiles[key]["pilot_sku"]]
            self.assertEqual(len(checked_claims(offer,sample)),3)
            with self.assertRaises(ValueError):
                checked_claims(offer,"Produto sem identificação")
