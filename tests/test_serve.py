"""The launcher: settings precedence, the printed banner, and the port check.

These are the parts of ``serve.py`` that a network install depends on and that
cannot be verified by opening the page once on the machine that serves it: the
wrong host means a phone gets "connection refused", and the wrong banner means
nobody knows which address to type.  Servers themselves are not started here —
``tests/test_web_api.py`` already drives the app over HTTP.
"""

from __future__ import annotations

import socket
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import serve  # noqa: E402


class SettingsTest(unittest.TestCase):
    def test_defaults_listen_on_every_interface(self):
        settings = serve.resolve_settings([], {})
        self.assertEqual(settings.host, "0.0.0.0")
        self.assertEqual(settings.port, 8765)
        self.assertFalse(settings.reload)
        self.assertFalse(settings.open_browser)
        self.assertTrue(settings.on_every_interface)

    def test_environment_can_configure_a_service(self):
        settings = serve.resolve_settings(
            [], {"HOST": "127.0.0.1", "PORT": "9000", "RELOAD": "1",
                 "OPEN_BROWSER": "yes"})
        self.assertEqual(settings.host, "127.0.0.1")
        self.assertEqual(settings.port, 9000)
        self.assertTrue(settings.reload)
        self.assertTrue(settings.open_browser)
        self.assertFalse(settings.on_every_interface)

    def test_flags_beat_the_environment(self):
        settings = serve.resolve_settings(
            ["--host", "0.0.0.0", "--port", "8080"], {"HOST": "127.0.0.1",
                                                      "PORT": "9000"})
        self.assertEqual(settings.host, "0.0.0.0")
        self.assertEqual(settings.port, 8080)

    def test_a_disabled_flag_stays_off(self):
        settings = serve.resolve_settings([], {"RELOAD": "0", "OPEN_BROWSER": "off"})
        self.assertFalse(settings.reload)
        self.assertFalse(settings.open_browser)

    def test_port_must_be_a_number(self):
        with self.assertRaises(SystemExit):
            serve.resolve_settings(["--port", "eighty"], {})

    def test_port_must_be_in_range(self):
        for bad in ("0", "65536", "-1"):
            with self.subTest(port=bad), self.assertRaises(SystemExit):
                serve.resolve_settings(["--port", bad], {})

    def test_local_url_is_the_loopback_spelling(self):
        settings = serve.resolve_settings(["--port", "8123"], {})
        self.assertEqual(settings.local_url, "http://127.0.0.1:8123")


class BannerTest(unittest.TestCase):
    def test_network_install_names_both_addresses(self):
        settings = serve.resolve_settings([], {})
        text = serve.banner(settings, ["192.168.1.23", "10.0.0.5"])
        self.assertIn("http://127.0.0.1:8765", text)
        self.assertIn("http://192.168.1.23:8765", text)
        self.assertIn("http://10.0.0.5:8765", text)
        self.assertIn("same Wi-Fi or network cable", text)

    def test_private_install_claims_no_network_access(self):
        settings = serve.resolve_settings(["--host", "127.0.0.1"], {})
        text = serve.banner(settings, ["192.168.1.23"])
        self.assertNotIn("192.168.1.23", text)
        self.assertIn("127.0.0.1 only", text)

    def test_no_address_found_is_said_out_loud(self):
        settings = serve.resolve_settings([], {})
        text = serve.banner(settings, [])
        self.assertIn("no network address found", text)

    def test_login_off_is_a_warning_not_a_note(self):
        settings = serve.resolve_settings([], {})
        self.assertIn("WARNING", serve.banner(settings, [], login_required=False))
        self.assertNotIn("WARNING", serve.banner(settings, [], login_required=True))

    def test_banner_tells_the_operator_how_to_stop(self):
        text = serve.banner(serve.resolve_settings([], {}), [])
        self.assertIn("Ctrl+C", text)


class AddressTest(unittest.TestCase):
    def test_addresses_are_ones_another_device_could_type(self):
        addresses = serve.lan_addresses()
        for address in addresses:
            self.assertFalse(address.startswith("127."), address)
            self.assertFalse(address.startswith("169.254."), address)
            parts = address.split(".")
            self.assertEqual(len(parts), 4, address)
            self.assertGreater(int(parts[0]), 0, address)

    def test_addresses_are_listed_once(self):
        addresses = serve.lan_addresses()
        self.assertEqual(len(addresses), len(set(addresses)))

    def test_port_check_sees_a_listening_socket(self):
        held = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            held.bind(("127.0.0.1", 0))
            held.listen(1)
            port = held.getsockname()[1]
            self.assertTrue(serve.port_in_use("127.0.0.1", port))
        finally:
            held.close()
        self.assertFalse(serve.port_in_use("127.0.0.1", port))

    def test_a_second_start_is_caught(self):
        # The case the check exists for: the app was started twice with the
        # same arguments, so uvicorn's own bind would fail on the second one.
        held = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            held.bind(("0.0.0.0", 0))
            held.listen(1)
            port = held.getsockname()[1]
            self.assertTrue(serve.port_in_use("0.0.0.0", port))
        finally:
            held.close()

    def test_a_free_port_is_reported_free(self):
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        self.assertFalse(serve.port_in_use("127.0.0.1", port))

    def test_uvicorn_is_given_the_app_by_name(self):
        # --reload can only work with an import string, never an app object.
        self.assertEqual(serve.APP, "server.main:app")


if __name__ == "__main__":
    unittest.main()
