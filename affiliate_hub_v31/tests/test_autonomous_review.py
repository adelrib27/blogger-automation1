"""Regressions for the independent factual trust boundary."""

import json
import unittest
from unittest.mock import patch

from affiliate_hub_v31.autonomous_review import (
    VerificationError, checked_claims, discovered_manufacturer_facts, discovered_structured_facts,
    extract_text, prose_hashes, verified_related_post, verify_affiliate_target,
)
from affiliate_hub_v31.independent_review import IndependentReviewError
from affiliate_hub_v31.structured_review_source import catalog_gtin, gtin_facts


class IndependentFactTests(unittest.TestCase):
    def setUp(self):
        self.profile = {"identity": ["marca exemplar", "modelo ab123"], "facts": [
            ("dimensions", r"largura: 30 cm", "A largura é de 30 cm."),
            ("material", r"material: vidro", "O corpo do produto é de vidro."),
        ]}

    def test_accepts_only_the_configured_exact_identity_and_both_facts(self):
        good = "Marca Exemplar Modelo AB123. Largura: 30 cm. Material: vidro."
        claims = checked_claims(self.profile, good)
        self.assertEqual([claim[2] for claim in claims], ["largura: 30 cm", "material: vidro"])
        for source in (good.replace("AB123", "AB131"), good.replace("30 cm", "31 cm"),
                       good.replace("vidro", "acrílico")):
            with self.assertRaises(VerificationError):
                checked_claims(self.profile, source)

    def test_discovery_uses_exact_manufacturer_path_and_rejects_redirects(self):
        trusted = "https://maker.example/catalog/model-ab123/"
        profile = {**self.profile, "query": "Marca Exemplar AB123",
                   "manufacturer_pages": [{"host": "maker.example",
                                           "path_prefix": "/catalog/", "path_model": "ab123"}],
                   "manufacturer_title_identity": "modelo ab123"}
        search = {"web": [{"url": "https://other.example/catalog/model-ab123/"},
                          {"url": "https://maker.example/catalog/model-ab1234/"},
                          {"url": trusted}]}
        good = "Marca Exemplar Modelo AB123. Largura: 30 cm. Material: vidro."
        for resolved in (trusted, "https://maker.example/catalog/model-ab124/"):
            with self.subTest(resolved=resolved), patch(
                    "affiliate_hub_v31.autonomous_review.firecrawl", return_value=search), patch(
                    "affiliate_hub_v31.autonomous_review.scrape_source", return_value={
                        "metadata": {"url": resolved, "title": "Marca Exemplar Modelo AB123"},
                        "markdown": good,
                    }) as scrape:
                paid = lambda kind, fetch: fetch()
                if resolved == trusted:
                    facts, _, _ = discovered_manufacturer_facts(profile, "fixture", paid)
                    self.assertEqual(len(facts), 2)
                else:
                    with self.assertRaisesRegex(VerificationError, "trusted_manufacturer_source"):
                        discovered_manufacturer_facts(profile, "fixture", paid)
                scrape.assert_called_once_with(trusted, "fixture")

    def test_canonical_source_fallback_requires_the_same_exact_model_and_facts(self):
        url = "https://maker.example/catalog/model-ab123/"
        profile = {**self.profile, "query": "Marca Exemplar AB123",
                   "manufacturer_pages": [{"host": "maker.example", "path_prefix": "/catalog/",
                                           "path_model": "ab123", "canonical_url": url}],
                   "manufacturer_title_identity": "modelo ab123"}
        with patch("affiliate_hub_v31.autonomous_review.firecrawl", return_value={"web": []}), patch(
                "affiliate_hub_v31.autonomous_review.scrape_source", return_value={
                    "metadata": {"url": url, "title": "Marca Exemplar Modelo AB123"},
                    "markdown": "Marca Exemplar Modelo AB123. Largura: 30 cm. Material: vidro.",
                }) as scrape:
            facts, _, _ = discovered_manufacturer_facts(profile, "fixture", lambda kind, fetch: fetch())
        self.assertEqual(len(facts), 2)
        scrape.assert_called_once_with(url, "fixture")

    def test_discovery_targets_single_host_and_reports_sanitized_reasons(self):
        url = "https://maker.example/catalog/model-ab123"
        profile = {**self.profile, "query": "Marca Exemplar AB123",
                   "manufacturer_pages": [{"host": "maker.example", "path_prefix": "/catalog/",
                                           "path_model": "ab123", "canonical_url": url}],
                   "manufacturer_title_identity": "modelo ab123"}
        good = "Marca Exemplar Modelo AB123. Largura: 30 cm. Material: vidro."
        for title in ("Outra página", "Marca Exemplar Modelo AB123"):
            with self.subTest(title=title), patch(
                    "affiliate_hub_v31.autonomous_review.firecrawl",
                    return_value={"web": []}) as search, patch(
                    "affiliate_hub_v31.autonomous_review.scrape_source", return_value={
                        "metadata": {"url": url + "/", "title": title}, "markdown": good}):
                paid = lambda kind, fetch: fetch()
                if title == "Outra página":
                    with self.assertRaisesRegex(
                            VerificationError,
                            "trusted_manufacturer_source_unavailable:title_identity_mismatch$"):
                        discovered_manufacturer_facts(profile, "fixture", paid)
                else:
                    facts, _, _ = discovered_manufacturer_facts(profile, "fixture", paid)
                    self.assertEqual(len(facts), 2)
                self.assertEqual(search.call_args.args[2]["query"],
                                 "site:maker.example Marca Exemplar AB123")

    def test_structured_discovery_reports_sanitized_subreasons(self):
        profile = {"gtin": "4006381333931"}
        policy = {"trusted_structured_hosts": ["loja.example"]}
        paid = lambda kind, fetch: fetch()
        cases = [
            ({"web": []}, "no_search_hits"),
            ({"web": [{"url": "https://outra.example/produto"}]},
             "hit_outside_trusted_host"),
        ]
        for search, reason in cases:
            with self.subTest(reason=reason), patch(
                    "affiliate_hub_v31.autonomous_review.firecrawl",
                    return_value=search) as firecrawl:
                with self.assertRaisesRegex(
                        VerificationError,
                        f"trusted_structured_source_unavailable:{reason}$"):
                    discovered_structured_facts(profile, policy, "fixture", paid)
                self.assertEqual(firecrawl.call_args.args[2]["query"],
                                 "site:loja.example 4006381333931")
        search = {"web": [{"url": "https://loja.example/produto"}]}
        scrape = {"metadata": {"url": "https://loja.example/produto"},
                  "rawHtml": '<script type="application/ld+json">'
                             '{"gtin13":"7006381333931","material":"vidro"}'
                             "</script>"}
        with patch("affiliate_hub_v31.autonomous_review.firecrawl",
                   side_effect=[search, scrape]):
            with self.assertRaisesRegex(
                    VerificationError,
                    "trusted_structured_source_unavailable:"
                    "trusted_source_gtin_mismatch$"):
                discovered_structured_facts(profile, policy, "fixture", paid)

    def test_structured_discovery_stops_after_provider_5xx_and_caps_scrapes(self):
        profile = {"gtin": "4006381333931"}
        policy = {"trusted_structured_hosts": ["loja.example"]}
        paid = lambda kind, fetch: fetch()
        hits = {"web": [{"url": f"https://loja.example/produto-{index}"}
                        for index in range(4)]}
        # Provedor 5xx: um unico scrape pago, sem queimar o orcamento do dia
        # raspando os demais hits do mesmo candidato.
        with patch("affiliate_hub_v31.autonomous_review.firecrawl",
                   side_effect=[hits, VerificationError("research_http_500")]) as firecrawl:
            with self.assertRaisesRegex(
                    VerificationError,
                    "trusted_structured_source_unavailable:research_http_500$"):
                discovered_structured_facts(profile, policy, "fixture", paid)
            self.assertEqual(firecrawl.call_count, 2)
        # Teto por candidato: no maximo 2 scrapes pagos mesmo com 4 hits.
        scrape = {"metadata": {"url": "https://loja.example/produto"},
                  "rawHtml": '<script type="application/ld+json">'
                             '{"gtin13":"7006381333931","material":"vidro"}'
                             "</script>"}
        with patch("affiliate_hub_v31.autonomous_review.firecrawl",
                   side_effect=[hits, scrape, scrape]) as firecrawl:
            with self.assertRaisesRegex(
                    VerificationError,
                    "trusted_structured_source_unavailable:"
                    "trusted_source_gtin_mismatch,trusted_source_gtin_mismatch,"
                    "scrape_cap_reached$"):
                discovered_structured_facts(profile, policy, "fixture", paid)
            self.assertEqual(firecrawl.call_count, 3)

    def test_manufacturer_discovery_stops_after_provider_5xx(self):
        profile = {**self.profile, "query": "Marca Exemplar AB123",
                   "manufacturer_pages": [{"host": "maker.example",
                                           "path_prefix": "/catalog/",
                                           "path_model": "ab123"}],
                   "manufacturer_title_identity": "modelo ab123"}
        search = {"web": [{"url": "https://maker.example/catalog/model-ab123/"},
                          {"url": "https://maker.example/catalog/model-ab123-extra/"}]}
        with patch("affiliate_hub_v31.autonomous_review.firecrawl",
                   return_value=search), patch(
                "affiliate_hub_v31.autonomous_review.scrape_source",
                side_effect=VerificationError("research_http_500")) as scrape:
            with self.assertRaisesRegex(
                    VerificationError,
                    "trusted_manufacturer_source_unavailable:research_http_500$"):
                discovered_manufacturer_facts(
                    profile, "fixture", lambda kind, fetch: fetch())
            scrape.assert_called_once()

    def test_configured_wordpress_reference_requires_exact_published_post(self):
        home = "https://casa.example/"
        url = home + "vasos/"
        profile = {"related": [url, "Vasos para sala"], "related_wordpress_id": 305, "cluster": "vasos"}
        valid = {"id": 305, "status": "publish", "link": url, "title": {"rendered": "Vasos para sala"}}
        for changes in ({}, {"id": 306}, {"status": "draft"}, {"link": home + "outro/"},
                        {"title": {"rendered": "Outro título"}}):
            with self.subTest(changes=changes), patch("affiliate_hub_v31.autonomous_review._read",
                    return_value=json.dumps({**valid, **changes}).encode()):
                if changes:
                    with self.assertRaises(VerificationError):
                        verified_related_post({"home": home}, profile)
                else:
                    self.assertEqual(verified_related_post({"home": home}, profile)["url"], url)

    def test_related_falls_back_to_exact_public_page_when_wp_json_unreachable(self):
        home = "https://casa.example/"
        url = home + "vasos/"
        profile = {"related": [url, "Vasos para sala"], "related_wordpress_id": 305, "cluster": "vasos"}
        page = b"<html><body><h1>Vasos para sala</h1><p>vasos</p></body></html>"
        with patch("affiliate_hub_v31.autonomous_review._read",
                   side_effect=[OSError("blocked"), page]):
            self.assertEqual(verified_related_post({"home": home}, profile)["url"], url)
        for side in ([OSError("blocked"), b"<html><body>outro</body></html>"],
                     [OSError("blocked"), OSError("blocked")]):
            with patch("affiliate_hub_v31.autonomous_review._read", side_effect=side):
                with self.assertRaisesRegex(VerificationError, "related_public_article_unverified"):
                    verified_related_post({"home": home}, profile)

    def test_authenticated_related_proof_requires_exact_published_post(self):
        home = "https://casa.example/"
        url = home + "vasos/"
        profile = {"related": [url, "Vasos para sala"], "related_wordpress_id": 305, "cluster": "vasos"}
        exact = [{"id": 305, "status": "publish", "link": url, "title": "Vasos para sala"}]
        with patch("affiliate_hub_v31.autonomous_review._read",
                   side_effect=AssertionError("public read must not run")):
            self.assertEqual(
                verified_related_post({"home": home}, profile, exact)["url"], url)
            for changes in ({"status": "draft"}, {"link": home + "outro/"},
                            {"title": "Outro título"}):
                with self.subTest(changes=changes), self.assertRaisesRegex(
                        VerificationError, "related_public_article_unverified"):
                    verified_related_post({"home": home}, profile,
                                          [{**exact[0], **changes}])

    def test_hidden_text_is_excluded_from_public_article_checks(self):
        raw = b"<main>Visible <p hidden>Override</p><script>False</script>Text</main>"
        self.assertEqual(extract_text(raw), "visible text")

    def test_detects_reused_prose_under_markup_changes(self):
        body = ("Meça os cantos e a passagem com a porta aberta e confirme com o "
                "vendedor quais peças fazem parte da oferta antes de comprar.")
        changed_markup = body.replace("passagem", "<em>passagem</em>").replace("antes", "antes,")
        self.assertEqual(prose_hashes("<p>"+body+"</p>"),
                         prose_hashes("<p>"+changed_markup+"</p>"))
        self.assertEqual(len(prose_hashes("<p>"+body+"</p>")), 1)

    def test_authorized_flags_cannot_substitute_for_a_measured_fact(self):
        with self.assertRaises(VerificationError):
            checked_claims(self.profile, "marca exemplar modelo ab123 authorized=true")

    def test_accepts_shopee_product_redirect_and_never_another_sku(self):
        verify_affiliate_target("https://shopee.com.br/opaanlp/101/303?utm_source=fixture",
                                "shopee:101:303")
        with patch("affiliate_hub_v31.autonomous_review.build_opener") as opener:
            with self.assertRaisesRegex(VerificationError, "wrong_sku"):
                verify_affiliate_target("https://shopee.com.br/opaanlp/101/999",
                                        "shopee:101:303")
            opener.return_value.open.assert_not_called()

    def test_structured_source_must_confirm_exact_checksum_and_facts(self):
        code = catalog_gtin("Vaso de exemplo. EAN: 4006381333931.")
        raw = (b'<script type="application/ld+json">{"@type":"Product",'
               b'"gtin13":"4006381333931","material":"vidro"}</script>')
        self.assertEqual(len(gtin_facts(raw, code)), 2)
        with self.assertRaises(IndependentReviewError):
            gtin_facts(raw.replace(b"4006381333931", b"7006381333931"), code)
        with self.assertRaises(IndependentReviewError):
            catalog_gtin("GTIN: 4006381333932")
        with self.assertRaises(IndependentReviewError):
            gtin_facts(raw.replace(b"vidro", b"alegacao-comercial"), code)
