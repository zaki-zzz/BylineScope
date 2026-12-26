"""Regression coverage for an OS-assigned port refused by browsers."""
import unittest
from unittest.mock import Mock, call, patch

import serve


class BrowserPort(unittest.TestCase):
    def test_skip_restricted_port_and_keep_the_selected_socket(self):
        first, second, last = [Mock(server_port=n) for n in (6000, 10080, 58015)]
        with patch.object(serve, "ThreadingHTTPServer", side_effect=[first, second, last]) as factory:
            chosen = serve.local_server()
        self.assertIs(chosen, last)
        self.assertEqual(factory.call_args_list, [call(("127.0.0.1", 0), serve.Site)] * 3)
        first.server_close.assert_called_once()
        second.server_close.assert_called_once()
        last.server_close.assert_not_called()

    def test_release_on_bind_failure(self):
        blocked = Mock(server_port=5060)
        with patch.object(serve, "ThreadingHTTPServer", side_effect=[blocked, OSError("unavailable")]):
            with self.assertRaises(OSError):
                serve.local_server()
        blocked.server_close.assert_called_once()

    def test_loopback_binding(self):
        with serve.local_server() as running:
            self.assertEqual(running.server_address[0], "127.0.0.1")
            self.assertGreaterEqual(running.server_port, 1024)
            self.assertNotIn(running.server_port, serve._WEB_BLOCKED)
