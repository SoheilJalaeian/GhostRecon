"""Read the local operating system's TCP listener table without probing hosts."""
import ipaddress
import os
import socket
from datetime import datetime, timezone

import psutil

from .services import get_service_name


def bind_scope(address):
    ip = ipaddress.ip_address(address)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if ip.is_unspecified:
        return "All interfaces"
    if ip.is_loopback:
        return "Loopback"
    return "Specific IP"


def process_name(pid):
    if pid is None:
        return None
    try:
        return psutil.Process(pid).name()
    except (psutil.Error, OSError):
        # Some owners are protected or may exit between the two OS calls.
        return None


def snapshot(server_port=None):
    names = {}
    rows = []
    for conn in psutil.net_connections(kind="tcp"):
        if conn.status != psutil.CONN_LISTEN or not conn.laddr:
            continue
        address, port = conn.laddr[:2]
        if (port == server_port and address == "127.0.0.1"
                and conn.pid in (None, os.getpid())):
            continue
        if conn.pid not in names:
            names[conn.pid] = process_name(conn.pid)
        rows.append({
            "port": port,
            "family": "IPv6" if conn.family == socket.AF_INET6 else "IPv4",
            "address": address,
            "scope": bind_scope(address),
            "pid": conn.pid,
            "process": names[conn.pid],
            "service": get_service_name(port),
        })
    rows.sort(key=lambda r: (r["port"], r["family"], r["address"], r["pid"] or 0))
    return {
        "host": socket.gethostname(),
        "captured": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "listeners": rows,
    }
