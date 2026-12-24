import socket
import ipaddress
from urllib.parse import urlparse

def validate_host(host):
    """
    Validate and resolve hostname to IP address.
    Returns the IP address as string.
    Raises ValueError for invalid IP addresses or hostnames that cannot be resolved.
    """
    # The terminal scanner uses AF_INET. Never trim an IPv6 address to
    # its first component or pass credentials through as a hostname.
    host = host.strip()
    parsed = urlparse(host if "://" in host else "//" + host)
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Enter a hostname without credentials")
    if parsed.netloc.count(":") > 1 or "[" in parsed.netloc:
        raise ValueError("The terminal interface only supports IPv4")
    if parsed.netloc.endswith(":") or parsed.port == 0:
        raise ValueError("Invalid port")
    host = parsed.hostname or ""
    if not host or any(char.isspace() for char in host):
        raise ValueError("Enter a valid hostname")

    try:
        # Check if input is already an IP address
        ipaddress.ip_address(host)
        return host
    except ValueError:
        try:
            # Check for valid hostname format
            if len(host) > 255 or any(len(part) > 63 for part in host.split('.')):
                raise ValueError("Invalid hostname length")

            # If not an IP address, try to resolve hostname
            return socket.gethostbyname(host)
        except socket.gaierror as e:
            raise ValueError(f"Could not resolve hostname '{host}': {str(e)}")
        except UnicodeError:
            raise ValueError("Invalid characters in hostname")

def validate_port_range(port_range):
    """
    Validate and parse port range string.
    Returns a list of ports to scan.
    """
    ports = []

    # Handle comma-separated values
    if ',' in port_range:
        for part in port_range.split(','):
            try:
                port = int(part.strip())
                if 1 <= port <= 65535:
                    ports.append(port)
                else:
                    raise ValueError(f"Port {port} is out of range (1-65535)")
            except ValueError:
                raise ValueError(f"Invalid port number: {part}")

    # Handle range format (e.g., "1-100")
    elif '-' in port_range:
        start, end = port_range.split('-')
        try:
            start_port = int(start.strip())
            end_port = int(end.strip())

            if not (1 <= start_port <= 65535 and 1 <= end_port <= 65535):
                raise ValueError("Port range must be between 1 and 65535")
            if start_port > end_port:
                raise ValueError("Starting port must be less than ending port")

            ports = list(range(start_port, end_port + 1))
        except ValueError as e:
            raise ValueError(f"Invalid port range: {str(e)}")

    # Handle single port
    else:
        try:
            port = int(port_range)
            if 1 <= port <= 65535:
                ports = [port]
            else:
                raise ValueError("Port must be between 1 and 65535")
        except ValueError:
            raise ValueError(f"Invalid port number: {port_range}")

    return ports
