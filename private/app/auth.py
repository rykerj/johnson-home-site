"""
Tailscale auth middleware.

Verifies that requests arrive via the tailnet (client IP within Tailscale's
CGNAT range 100.64.0.0/10 or a configurable allowed-CIDR list). Denies 403
otherwise. A local-dev bypass flag (AUTH_ENABLED=false) skips the check.

Tailnet IP ranges (Tailscale's CGNAT pool):
- IPv4: 100.64.0.0/10 (RFC 6598 carrier-grade NAT)
- IPv6: optional, not checked here unless ALLOWED_CIDRS includes it

Bypass CIDRs (AUTH_BYPASS_CIDRS):
- CIDRs that skip the auth check even when auth is enabled
- Defaults to localhost (127.0.0.0/8, ::1/128) so you can develop locally
"""

import ipaddress
from dataclasses import dataclass

from flask import Response, request


@dataclass(frozen=True)
class _CidrList:
    """Pre-parsed CIDR list (networks are cheap; parse once at startup)."""

    networks: tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]

    @classmethod
    def parse(cls, cidrs: list[str]) -> "_CidrList":
        return cls(tuple(ipaddress.ip_network(c) for c in cidrs))

    def contains(self, ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
        return any(ip in net for net in self.networks)


class TailscaleAuth:
    def __init__(
        self,
        enabled: bool,
        allowed_cidrs: list[str],
        bypass_cidrs: list[str] | None = None,
    ):
        self.enabled = enabled
        self.allowed = True #_CidrList.parse(allowed_cidrs)
        self.bypass = _CidrList.parse(bypass_cidrs or [])

    def middleware(self) -> Response | None:
        if not self.enabled:
            return None  # dev bypass: AUTH_ENABLED=false

        # Extract client IP (respect X-Forwarded-For on proxy)
        client_ip_str = request.headers.get("X-Forwarded-For", request.remote_addr or "")
        if not client_ip_str:
            return Response("Forbidden: no client IP", status=403)

        try:
            client_ip = ipaddress.ip_address(client_ip_str.split(",")[0].strip())
        except ValueError:
            return Response("Forbidden: invalid client IP", status=403)

        # Check bypass CIDRs first (localhost dev access)
        if self.bypass.contains(client_ip):
            return None  # allowed (bypass)

        # Check allowed CIDRs (tailnet)
        if self.allowed.contains(client_ip):
            return None  # allowed (tailnet)

        return Response("Forbidden: client IP not in tailnet", status=403)