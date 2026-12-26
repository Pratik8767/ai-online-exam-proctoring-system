"""Finds an address of this computer that other devices can open."""

import socket
from urllib.parse import urlsplit

from app.core.config import settings

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def get_public_url(request_url: str) -> str:
    """Return the address for QR codes, without a slash at the end.

    A phone cannot open "localhost", so it is replaced by the network address.
    """
    if settings.public_url:
        return settings.public_url.rstrip("/")
    parts = urlsplit(request_url)
    if parts.hostname not in LOCAL_HOSTS:
        return f"{parts.scheme}://{parts.netloc}"
    port = f":{parts.port}" if parts.port else ""
    return f"{parts.scheme}://{find_network_address()}{port}"


def find_network_address() -> str:
    """Return the address in the current Wi-Fi or cable network, or localhost without one."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as connection:
        try:
            # Nothing is sent. The system only selects the network it would use.
            connection.connect(("10.255.255.255", 1))
            return connection.getsockname()[0]
        except OSError:
            return "localhost"
