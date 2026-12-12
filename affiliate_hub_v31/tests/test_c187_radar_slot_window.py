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
    def setUp(self):
        self.scheduler = (ROOT / ".github/workflows"
                          / "v31_autonomous_draft_scheduler.yml").read_text()
        self.reusable = (ROOT / ".github/workflows"
                         / "v31_independent_review_draft.yml").read_text()

    def test_window_gate_and_catchup_wired(self):
        self.assertIn("radar_live_window_status", self.scheduler)
        self.assertIn("RADAR_SLOT_OUTSIDE_WINDOW", self.scheduler)
        self.assertIn("RADAR_SLOT_ALREADY_ATTEMPTED_TODAY", self.scheduler)
        self.assertIn("radar_research_attempts_today", self.scheduler)
        self.assertIn("cron: '30 14 * * *'", self.scheduler)

    def test_release_follows_confirmed_slot_not_cron_string(self):
        release = self.scheduler.split("\n  release:\n")[1] \
            .split("\n  audit:\n")[0]
        self.assertIn("needs.choose-one.outputs.radar_slot == 'true'", release)
        self.assertNotIn("github.event.schedule", release)
        self.assertIn("environment: v31-autonomous-live", release)
        self.assertIn("needs.draft.outputs.verified_draft != ''", release)

    def test_slot_alert_opens_deduplicated_issue(self):
        alert = self.scheduler.split("\n  radar-slot-alert:\n")[1]
        self.assertIn("issues: write", alert)
        self.assertIn("gh issue create", alert)
        self.assertIn("Radar slot 11h30 sem publicação", alert)
        self.assertIn("radar_slot_missed", alert)

    def test_history_step_retries_transient_and_logs_safe_code(self):
        self.assertIn("read_draft_history_with_retry", self.reusable)
        self.assertIn("authenticated_cms_history_failed_closed:", self.reusable)
        self.assertIn("history_error_code", self.reusable)


if __name__ == "__main__":
    unittest.main()
