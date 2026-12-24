import unittest
from unittest.mock import patch, MagicMock
import socket
from ghostrecon.scanner import PortScanner

class TestPortScanner(unittest.TestCase):
    def setUp(self):
        self.scanner = PortScanner("127.0.0.1", [80, 443], 2)

    def test_timeout_is_not_global(self):
        previous = socket.getdefaulttimeout()
        self.addCleanup(socket.setdefaulttimeout, previous)
        socket.setdefaulttimeout(None)
        PortScanner("127.0.0.1", [80], 1)
        self.assertIsNone(socket.getdefaulttimeout())

    @patch('socket.socket')
    def test_check_port_open(self, mock_socket):
        """Test port checking when port is open"""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 0
        mock_socket.return_value = mock_sock

        port, is_open, service = self.scanner.check_port(80)
        self.assertEqual(port, 80)
        self.assertTrue(is_open)
        self.assertEqual(service, "HTTP")
        mock_sock.settimeout.assert_called_once_with(self.scanner.timeout)
        mock_sock.close.assert_called_once()

    @patch('socket.socket')
    def test_check_port_closed(self, mock_socket):
        """Test port checking when port is closed"""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 1
        mock_socket.return_value = mock_sock

        port, is_open, service = self.scanner.check_port(80)
        self.assertEqual(port, 80)
        self.assertFalse(is_open)
        self.assertIsNone(service)

    @patch('socket.socket')
    def test_check_port_error(self, mock_socket):
        """Test port checking when socket error occurs"""
        mock_sock = MagicMock()
        mock_sock.connect_ex.side_effect = socket.error("Test error")
        mock_socket.return_value = mock_sock

        port, is_open, service = self.scanner.check_port(80)
        self.assertEqual(port, 80)
        self.assertFalse(is_open)
        self.assertIsNone(service)
