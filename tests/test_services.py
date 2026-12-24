import unittest
from ghostrecon.services import get_service_name, COMMON_PORTS

class TestServices(unittest.TestCase):
    def test_get_service_name_known_ports(self):
        """Test service name resolution for known ports"""
        self.assertEqual(get_service_name(80), "HTTP")
        self.assertEqual(get_service_name(443), "HTTPS")
        self.assertEqual(get_service_name(22), "SSH")
    
    def test_get_service_name_unknown_ports(self):
        """Test service name resolution for unknown ports"""
        self.assertEqual(get_service_name(12345), "Unknown")
        self.assertEqual(get_service_name(0), "Unknown")
    
    def test_common_ports_validity(self):
        """Test that common ports dictionary is properly structured"""
        self.assertIsInstance(COMMON_PORTS, dict)
        for port, service in COMMON_PORTS.items():
            self.assertIsInstance(port, int)
            self.assertIsInstance(service, str)
            self.assertTrue(1 <= port <= 65535)
