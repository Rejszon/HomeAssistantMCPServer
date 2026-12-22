"""Security policy for Home Assistant actions."""

from dataclasses import dataclass

from ha_mcp.domain.exceptions import ServiceSecurityError


@dataclass(frozen=True)
class SecurityPolicy:
    """Control which actions the server exposes and executes."""

    read_only: bool
    blocked_domains: frozenset[str]

    def allows_domain(self, domain: str) -> bool:
        """Return whether the action domain is allowed."""
        return domain not in self.blocked_domains

    def ensure_domain_allowed(self, domain: str) -> None:
        """Reject requests for an action in a blocked domain."""
        if not self.allows_domain(domain):
            raise ServiceSecurityError(
                f"Action domain '{domain}' is blocked by server configuration."
            )

    def ensure_call_allowed(self, domain: str) -> None:
        """Allow execution only when writes and the action domain are allowed."""
        if self.read_only:
            raise ServiceSecurityError("Service calls are disabled in read-only mode.")
        self.ensure_domain_allowed(domain)
