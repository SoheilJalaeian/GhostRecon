import unittest
import socket
from unittest.mock import patch
from ghostrecon.utils import validate_host, validate_port_range

class TestUtils(unittest.TestCase):
    @patch("socket.gethostbyname")
    def test_reject_ambiguous_targets_before_dns(self, resolve):
        for host in ("", "::1", "2001:db8::1", "http://[::1]", "http://user@example.test",
                     "localhost:bad", "localhost:65536", "host name"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                validate_host(host)
        resolve.assert_not_called()

    def test_validate_host_with_ip(self):
        """Test validation of IP addresses"""
        self.assertEqual(validate_host("127.0.0.1"), "127.0.0.1")
        self.assertEqual(validate_host("192.0.2.1"), "192.0.2.1")

    def test_validate_host_with_hostname(self):
        """Test validation of hostnames"""
        with patch("socket.gethostbyname", return_value="127.0.0.1"):
            self.assertEqual(validate_host("example.test"), "127.0.0.1")

    def test_validate_host_with_invalid_input(self):
        """Test validation with invalid inputs"""
        with patch("socket.gethostbyname", side_effect=socket.gaierror()):
            with self.assertRaises(ValueError):
                validate_host("invalid.domain.test")
            with self.assertRaises(ValueError):
                validate_host("256.256.256.256")

    def test_validate_port_range_single(self):
        """Test validation of single port"""
        self.assertEqual(validate_port_range("80"), [80])
        self.assertEqual(validate_port_range("443"), [443])

    def test_validate_port_range_list(self):
        """Test validation of comma-separated ports"""
        self.assertEqual(validate_port_range("80,443,8080"), [80, 443, 8080])

    def test_validate_port_range_range(self):
        """Test validation of port ranges"""
        self.assertEqual(validate_port_range("80-83"), [80, 81, 82, 83])

    def test_validate_port_range_invalid(self):
        """Test validation with invalid inputs"""
        with self.assertRaises(ValueError):
            validate_port_range("0")  # Below valid range
        with self.assertRaises(ValueError):
            validate_port_range("65536")  # Above valid range
        with self.assertRaises(ValueError):
            validate_port_range("80-70")  # Invalid range
        with self.assertRaises(ValueError):
            validate_port_range("abc")  # Invalid format
