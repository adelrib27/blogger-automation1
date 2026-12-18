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


if __name__ == "__main__":
    unittest.main()
