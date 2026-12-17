"""C187: janela local do slot Radar, catch-up, alerta e histórico CMS.

O evento dedicado das 11h30 pode atrasar horas no GitHub e disparar de
madrugada com a mesma string de schedule, consumindo a tentativa do dia.
A janela America/Recife passa a ser a autoridade; fora dela nada roda,
dentro dela o cron do piloto é catch-up sem repetir pesquisa já gasta.
"""
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from affiliate_hub_v31 import site_request_queue as q
from affiliate_hub_v31.reviewed_draft_delivery import (
    ReviewedDraftError, history_error_code, history_error_is_transient,
    read_draft_history_with_retry,
)

RECIFE = ZoneInfo("America/Recife")
ROOT = Path(__file__).resolve().parents[2]


def epoch(hour, minute, day=13):
    return int(datetime(2026, 12, day, hour, minute, tzinfo=RECIFE).timestamp())


class RadarWindowTests(unittest.TestCase):
    def test_window_boundaries_recife(self):
        self.assertEqual(q.radar_live_window_status(now_epoch=epoch(2, 8)),
                         "BEFORE_WINDOW")   # madrugada: não consome
        self.assertEqual(q.radar_live_window_status(now_epoch=epoch(11, 29)),
                         "BEFORE_WINDOW")
        self.assertEqual(q.radar_live_window_status(now_epoch=epoch(11, 30)),
                         "IN_WINDOW")
        self.assertEqual(q.radar_live_window_status(now_epoch=epoch(12, 52)),
                         "IN_WINDOW")       # catch-up do piloto
        self.assertEqual(q.radar_live_window_status(now_epoch=epoch(13, 0)),
                         "AFTER_WINDOW")
        self.assertEqual(q.radar_live_window_status(now_epoch=epoch(23, 59)),
                         "AFTER_WINDOW")

    def test_delayed_dedicated_cron_skips_instead_of_failing(self):
        scheduler = (ROOT / ".github/workflows/v31_autonomous_draft_scheduler.yml").read_text(encoding="utf-8")
        self.assertIn("RADAR_SLOT_OUTSIDE_WINDOW_SKIP", scheduler)
        self.assertIn("radar_live_window_status(now_epoch=int(time.time()))", scheduler)

    def test_window_rejects_untrusted_epoch(self):
        for bad in (-1, 1.5, "now", None, True):
            with self.assertRaises(ValueError):
                q.radar_live_window_status(now_epoch=bad)

    def test_research_attempts_today_read_only(self):
        def query(sql, params):
            self.assertTrue(sql.strip().startswith("SELECT"))
            self.assertEqual(params[0], "wordpress_radartechbr")
            self.assertEqual(params[1], "radarwp")
            self.assertEqual(params[2], "2026-12-13")
            return [{"used": 2}]
        self.assertEqual(
            q.radar_research_attempts_today(query, now_epoch=epoch(11, 42)), 2)

    def test_research_attempts_untrusted_rows_fail_closed(self):
        for rows in ([], [{"used": -1}], [{"used": "2"}], [{"used": 0, "x": 1}]):
            with self.assertRaises(ValueError):
                q.radar_research_attempts_today(
                    lambda sql, params, rows=rows: rows, now_epoch=epoch(11, 42))


class HistoryRetryTests(unittest.TestCase):
    def test_transient_codes_retry_then_succeed(self):
        calls = []

        def reader(site_key):
            calls.append(site_key)
            if len(calls) < 3:
                raise ReviewedDraftError("wordpress_http_503")
            return {"site_key": site_key}

        result = read_draft_history_with_retry(
            "wordpress_radartechbr", sleep=lambda seconds: None, reader=reader)
        self.assertEqual(result["site_key"], "wordpress_radartechbr")
        self.assertEqual(len(calls), 3)

    def test_credential_refusal_never_retries(self):
        calls = []

        def reader(site_key):
            calls.append(site_key)
            raise ReviewedDraftError("wordpress_http_401")

        with self.assertRaises(ReviewedDraftError):
            read_draft_history_with_retry(
                "wordpress_radartechbr", sleep=lambda seconds: None,
                reader=reader)
        self.assertEqual(len(calls), 1)

    def test_transient_classification_and_safe_code(self):
        self.assertTrue(history_error_is_transient(
            ReviewedDraftError("wordpress_http_429")))
        self.assertTrue(history_error_is_transient(
            ReviewedDraftError("wordpress_http_URLError")))
        self.assertFalse(history_error_is_transient(
            ReviewedDraftError("wordpress_http_403")))
        self.assertFalse(history_error_is_transient(
            ReviewedDraftError("wordpress_identity_mismatch")))
        self.assertEqual(
            history_error_code(ReviewedDraftError("wordpress_http_401")),
            "wordpress_http_401")
        self.assertTrue(history_error_code(
            RuntimeError("segredo qualquer")).startswith("unclassified_"))


class SchedulerContractTests(unittest.TestCase):
    """A integração GitHub não tem permissão workflows: a janela é
    imposta no código que o scheduler já chama, e a fiação completa
    (release por output + alerta com issue) vai como patch aplicável
    pelo proprietário em c187_workflow_patches/."""

    def setUp(self):
        self.scheduler = (ROOT / ".github/workflows"
                          / "v31_autonomous_draft_scheduler.yml").read_text()
        self.reusable = (ROOT / ".github/workflows"
                         / "v31_independent_review_draft.yml").read_text()
        patches = ROOT / "affiliate_hub_v31/c187_workflow_patches"
        self.scheduler_patch = (
            patches / "v31_autonomous_draft_scheduler.patch").read_text()
        self.reusable_patch = (
            patches / "v31_independent_review_draft.patch").read_text()

    def test_code_enforces_window_without_workflow_edit(self):
        self.assertIn("radar_scheduled_sites", self.scheduler)
        self.assertIn("cron: '30 14 * * *'", self.scheduler)
        review = (ROOT / "affiliate_hub_v31/autonomous_review.py").read_text()
        self.assertIn("radar_outside_live_window", review)
        self.assertIn("radar_slot_already_attempted_today", review)

    def test_workflow_patch_wires_window_catchup_and_release(self):
        self.assertIn("radar_live_window_status", self.scheduler_patch)
        self.assertIn("RADAR_SLOT_OUTSIDE_WINDOW", self.scheduler_patch)
        self.assertIn("needs.choose-one.outputs.radar_slot == 'true'",
                      self.scheduler_patch)
        self.assertIn("RADAR_SLOT_DIAGNOSTIC", self.scheduler_patch)

    def test_workflow_patch_alert_opens_deduplicated_issue(self):
        self.assertIn("radar-slot-alert", self.scheduler_patch)
        self.assertIn("issues: write", self.scheduler_patch)
        self.assertIn("gh issue create", self.scheduler_patch)
        self.assertIn("Radar slot 11h30 sem publicação", self.scheduler_patch)

    def test_history_retry_active_and_patch_logs_safe_code(self):
        # Retry já ativo via read_draft_history, sem editar o workflow.
        self.assertIn("read_draft_history", self.reusable)
        delivery = (ROOT / "affiliate_hub_v31"
                    / "reviewed_draft_delivery.py").read_text()
        self.assertIn("return read_draft_history_with_retry(site_key)",
                      delivery)
        self.assertIn("authenticated_cms_history_failed_closed:",
                      self.reusable_patch)
        self.assertIn("history_error_code", self.reusable_patch)


class RadarGuardTests(unittest.TestCase):
    def test_guard_applies_only_to_automatic_radar_cycle(self):
        from affiliate_hub_v31.autonomous_review import (
            _radar_slot_guard_applies)
        self.assertTrue(_radar_slot_guard_applies(
            "wordpress_radartechbr", pilot=False, probe=False, digest=None))
        self.assertFalse(_radar_slot_guard_applies(
            "wordpress_radartechbr", pilot=True, probe=False, digest=None))
        self.assertFalse(_radar_slot_guard_applies(
            "wordpress_casa_decoracao", pilot=False, probe=False,
            digest=None))


if __name__ == "__main__":
    unittest.main()
