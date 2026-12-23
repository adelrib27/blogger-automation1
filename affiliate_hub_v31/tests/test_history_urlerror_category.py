import socket
import ssl
import unittest
import urllib.error

from affiliate_hub_v31.automatic_wordpress_drafts import _url_error_category
from affiliate_hub_v31.reviewed_draft_delivery import ReviewedDraftError, history_error_is_transient


class HistoryUrlErrorCategoryTests(unittest.TestCase):
    def test_timeout_category(self):
        self.assertEqual(_url_error_category(urllib.error.URLError(TimeoutError())), "timeout")
        self.assertEqual(_url_error_category(urllib.error.URLError(socket.timeout())), "timeout")

    def test_other_categories(self):
        self.assertEqual(_url_error_category(urllib.error.URLError(socket.gaierror())), "dns")
        self.assertEqual(_url_error_category(urllib.error.URLError(ssl.SSLError())), "ssl")
        self.assertEqual(_url_error_category(urllib.error.URLError(ConnectionResetError())), "connection_reset")
        self.assertEqual(_url_error_category(urllib.error.URLError("sem motivo tipado")), "other")

    def test_categorized_code_stays_transient(self):
        self.assertTrue(history_error_is_transient(ReviewedDraftError("wordpress_http_URLError_timeout")))
        self.assertTrue(history_error_is_transient(ReviewedDraftError("wordpress_http_URLError_other")))

    def test_refused_aborted_broken_pipe(self):
        self.assertEqual(_url_error_category(urllib.error.URLError(ConnectionRefusedError())), "connection_refused")
        self.assertEqual(_url_error_category(urllib.error.URLError(ConnectionAbortedError())), "connection_aborted")
        self.assertEqual(_url_error_category(urllib.error.URLError(BrokenPipeError())), "broken_pipe")

    def test_oserror_errno_and_reason_class(self):
        self.assertEqual(_url_error_category(urllib.error.URLError(OSError(101, "net unreachable"))), "oserror_101")
        self.assertEqual(_url_error_category(urllib.error.URLError(ValueError("x"))), "other_ValueError")
        # mensagem da razão nunca vaza para a categoria
        cat = _url_error_category(urllib.error.URLError(OSError(110, "host secreto")))
        self.assertNotIn("secreto", cat)

    def test_new_categories_stay_transient(self):
        for code in ("wordpress_http_URLError_connection_refused",
                     "wordpress_http_URLError_oserror_101",
                     "wordpress_http_URLError_other_ValueError"):
            self.assertTrue(history_error_is_transient(ReviewedDraftError(code)))


if __name__ == "__main__":
    unittest.main()
