import importlib.util
import pathlib
import unittest

MODULE_PATH = pathlib.Path(__file__).parents[1] / "tools" / "api_probe.py"
SPEC = importlib.util.spec_from_file_location("api_probe", MODULE_PATH)
api_probe = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(api_probe)


class ApiProbeTests(unittest.TestCase):
    def test_https_url_allowed(self):
        self.assertEqual(api_probe.validate_url("https://example.com/v1", False), "https://example.com/v1")

    def test_http_requires_explicit_flag(self):
        with self.assertRaises(ValueError):
            api_probe.validate_url("http://127.0.0.1:8000/health", False)
        self.assertEqual(api_probe.validate_url("http://127.0.0.1:8000/health", True), "http://127.0.0.1:8000/health")

    def test_ftp_scheme_rejected(self):
        with self.assertRaises(ValueError):
            api_probe.validate_url("ftp://example.com/file", True)

    def test_missing_host_rejected(self):
        with self.assertRaises(ValueError):
            api_probe.validate_url("https:///missing-host", False)

    def test_embedded_credentials_rejected(self):
        with self.assertRaises(ValueError):
            api_probe.validate_url("https://user:pass@example.com", False)

    def test_fragment_rejected(self):
        with self.assertRaises(ValueError):
            api_probe.validate_url("https://example.com/path#section", False)

    def test_header_parser(self):
        self.assertEqual(api_probe.parse_headers(["X-Test: yes"]), {"X-Test": "yes"})

    def test_header_value_colon_preserved(self):
        self.assertEqual(api_probe.parse_headers(["X-Test: a:b"])["X-Test"], "a:b")

    def test_header_missing_colon_rejected(self):
        with self.assertRaises(ValueError):
            api_probe.parse_headers(["X-Test"])

    def test_header_empty_name_rejected(self):
        with self.assertRaises(ValueError):
            api_probe.parse_headers([": value"])

    def test_header_newline_rejected(self):
        with self.assertRaises(ValueError):
            api_probe.parse_headers(["X-Test: good\r\nInjected: bad"])

    def test_json_response_pretty_printed(self):
        self.assertEqual(api_probe.render_body(b'{"ok":true}', "application/json"), '{\n  "ok": true\n}')

    def test_invalid_json_content_falls_back_to_text(self):
        self.assertEqual(api_probe.render_body(b'not-json', "application/json"), "not-json")

    def test_non_json_body_preserved(self):
        self.assertEqual(api_probe.render_body(b"plain text", "text/plain"), "plain text")

    def test_invalid_utf8_replaced_safely(self):
        self.assertEqual(api_probe.render_body(b"bad:\xff", "text/plain"), "bad:\ufffd")


if __name__ == "__main__":
    unittest.main()
