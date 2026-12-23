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
        self.assertTrue(api_probe.validate_url("http://127.0.0.1:8000/health", True))

    def test_embedded_credentials_rejected(self):
        with self.assertRaises(ValueError):
            api_probe.validate_url("https://user:pass@example.com", False)

    def test_header_parser(self):
        self.assertEqual(api_probe.parse_headers(["X-Test: yes"]), {"X-Test": "yes"})

    def test_header_newline_rejected(self):
        with self.assertRaises(ValueError):
            api_probe.parse_headers(["X-Test: good\r\nInjected: bad"])

    def test_json_response_pretty_printed(self):
        self.assertEqual(api_probe.render_body(b'{"ok":true}', "application/json"), '{\n  "ok": true\n}')


if __name__ == "__main__":
    unittest.main()
