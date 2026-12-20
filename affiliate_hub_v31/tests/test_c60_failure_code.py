"""C60: código de falha sanitizado do writer WordPress universal."""
import unittest

from affiliate_hub_v31 import automatic_wordpress_drafts as m


class FailureCodeTest(unittest.TestCase):
    def test_lowercase_code_passes(self):
        self.assertEqual(
            m._failure_code(m.WordPressAutoDraftError("wordpress_http_503")),
            "wordpress_http_503")

    def test_network_code_with_exception_class_passes(self):
        # Regressão 2026-12-20: run Universal WordPress #32 falhou só com
        # "WordPressAutoDraftError" porque o código de rede tem maiúsculas.
        self.assertEqual(
            m._failure_code(
                m.WordPressAutoDraftError("wordpress_http_URLError_timeout")),
            "wordpress_http_URLError_timeout")
        self.assertEqual(
            m._failure_code(
                m.WordPressAutoDraftError("wordpress_http_TimeoutError")),
            "wordpress_http_TimeoutError")

    def test_unsafe_message_falls_back_to_class_name(self):
        for message in (
                "falha em https://exemplo.com/wp-json?token=segredo",
                "erro com espaços",
                "codigo:com-dois-pontos",
                "ab"):
            self.assertEqual(
                m._failure_code(m.WordPressAutoDraftError(message)),
                "WordPressAutoDraftError")

    def test_foreign_exception_falls_back_to_class_name(self):
        self.assertEqual(m._failure_code(RuntimeError("detalhe interno")),
                         "RuntimeError")


if __name__ == "__main__":
    unittest.main()
